
import os
import re
import sqlite3
import hashlib
from pathlib import Path
from typing import List

from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from pypdf import PdfReader

BASE_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BASE_DIR / "uploads"
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "scholarsphere.db"

UPLOAD_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

app = FastAPI(
    title="ScholarSphere API",
    description="Local RAG-based document assistant",
    version="1.0.0"
)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                file_hash TEXT UNIQUE NOT NULL,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                page_number INTEGER,
                chunk_text TEXT NOT NULL,
                FOREIGN KEY(document_id)
                    REFERENCES documents(id) ON DELETE CASCADE
            )
        """)

        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts
            USING fts5(
                chunk_text,
                content='chunks',
                content_rowid='id',
                tokenize='unicode61'
            )
        """)

        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS chunks_ai
            AFTER INSERT ON chunks BEGIN
                INSERT INTO chunks_fts(rowid, chunk_text)
                VALUES (new.id, new.chunk_text);
            END;
        """)

        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS chunks_ad
            AFTER DELETE ON chunks BEGIN
                INSERT INTO chunks_fts(
                    chunks_fts, rowid, chunk_text
                )
                VALUES ('delete', old.id, old.chunk_text);
            END;
        """)


initialize_database()


def extract_document(file_path: Path, extension: str):
    pages = []

    if extension == ".pdf":
        reader = PdfReader(str(file_path))

        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            if text.strip():
                pages.append((page_number, text))

    elif extension == ".txt":
        text = file_path.read_text(
            encoding="utf-8-sig",
            errors="replace"
        )
        pages.append((1, text))

    return pages


def clean_text(text: str):
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def create_chunks(text: str, chunk_size=180, overlap=35):
    words = text.split()
    chunks = []

    start = 0

    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end])

        if chunk.strip():
            chunks.append(chunk)

        if end == len(words):
            break

        start = end - overlap

    return chunks


def process_document(file_path: Path, extension: str):
    pages = extract_document(file_path, extension)
    all_chunks = []

    for page_number, page_text in pages:
        cleaned = clean_text(page_text)

        for chunk in create_chunks(cleaned):
            all_chunks.append((page_number, chunk))

    return all_chunks


class QuestionRequest(BaseModel):
    question: str
    top_k: int = 5


def build_search_query(question: str):
    words = re.findall(r"[A-Za-z0-9_]+", question.lower())

    # Remove duplicate terms and very short words
    words = list(dict.fromkeys(
        word for word in words if len(word) > 1
    ))

    if not words:
        return ""

    # FTS5 OR search allows retrieval of partially matching passages
    return " OR ".join(f'"{word}"' for word in words[:20])


def retrieve_chunks(question: str, top_k: int):
    query = build_search_query(question)

    if not query:
        return []

    with get_db() as conn:
        results = conn.execute("""
            SELECT
                chunks.id,
                chunks.chunk_text,
                chunks.page_number,
                documents.filename,
                bm25(chunks_fts) AS relevance
            FROM chunks_fts
            JOIN chunks
                ON chunks.id = chunks_fts.rowid
            JOIN documents
                ON documents.id = chunks.document_id
            WHERE chunks_fts MATCH ?
            ORDER BY relevance ASC
            LIMIT ?
        """, (query, min(max(top_k, 1), 10))).fetchall()

    return [dict(row) for row in results]


def extractive_answer(question: str, results: List[dict]):
    if not results:
        return (
            "I could not find relevant information in your uploaded "
            "documents. Please upload a document containing this topic."
        )

    question_words = set(
        re.findall(r"[a-zA-Z0-9]+", question.lower())
    )

    candidates = []

    for result in results:
        sentences = re.split(
            r"(?<=[.!?])\s+",
            result["chunk_text"]
        )

        for sentence in sentences:
            sentence = sentence.strip()

            if len(sentence) < 20:
                continue

            sentence_words = set(
                re.findall(r"[a-zA-Z0-9]+", sentence.lower())
            )

            overlap = len(question_words & sentence_words)

            if overlap:
                candidates.append({
                    "sentence": sentence,
                    "score": overlap,
                    "filename": result["filename"],
                    "page": result["page_number"]
                })

    # Prioritize sentences containing the most query terms
    candidates.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    selected = []
    seen = set()

    for item in candidates:
        key = item["sentence"].lower()

        if key not in seen:
            selected.append(item)
            seen.add(key)

        if len(selected) == 5:
            break

    if not selected:
        selected = [{
            "sentence": results[0]["chunk_text"],
            "filename": results[0]["filename"],
            "page": results[0]["page_number"]
        }]

    answer = " ".join(item["sentence"] for item in selected)

    citations = []

    for item in selected:
        citation = {
            "filename": item["filename"],
            "page": item["page"]
        }

        if citation not in citations:
            citations.append(citation)

    return answer, citations


@app.get("/")
def home():
    return {
        "message": "Welcome to ScholarSphere API",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    filename = Path(file.filename or "").name
    extension = Path(filename).suffix.lower()

    if extension not in [".pdf", ".txt"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are supported"
        )

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="Maximum file size is 20 MB"
        )

    file_hash = hashlib.sha256(content).hexdigest()

    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM documents WHERE file_hash = ?",
            (file_hash,)
        ).fetchone()

        if existing:
            return {
                "message": "Document already exists",
                "document_id": existing["id"]
            }

    safe_name = f"{file_hash[:12]}_{filename}"
    file_path = UPLOAD_DIR / safe_name
    file_path.write_bytes(content)

    try:
        chunks = process_document(file_path, extension)

        if not chunks:
            raise ValueError(
                "No readable text found in this document"
            )

        with get_db() as conn:
            cursor = conn.execute("""
                INSERT INTO documents(filename, file_hash)
                VALUES (?, ?)
            """, (filename, file_hash))

            document_id = cursor.lastrowid

            for page_number, chunk in chunks:
                conn.execute("""
                    INSERT INTO chunks(
                        document_id, page_number, chunk_text
                    )
                    VALUES (?, ?, ?)
                """, (document_id, page_number, chunk))

        return {
            "message": "Document uploaded and indexed successfully",
            "document_id": document_id,
            "filename": filename,
            "total_chunks": len(chunks)
        }

    except Exception as error:
        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@app.post("/ask")
def ask_question(request: QuestionRequest):
    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    results = retrieve_chunks(
        request.question,
        request.top_k
    )

    if not results:
        return {
            "question": request.question,
            "answer": (
                "No relevant information was found "
                "in your uploaded documents."
            ),
            "citations": [],
            "retrieved_chunks": 0
        }

    answer, citations = extractive_answer(
        request.question,
        results
    )

    return {
        "question": request.question,
        "answer": answer,
        "citations": citations,
        "retrieved_chunks": len(results)
    }


@app.get("/documents")
def list_documents():
    with get_db() as conn:
        documents = conn.execute("""
            SELECT
                d.id,
                d.filename,
                d.uploaded_at,
                COUNT(c.id) AS total_chunks
            FROM documents d
            LEFT JOIN chunks c
                ON d.id = c.document_id
            GROUP BY d.id
            ORDER BY d.id DESC
        """).fetchall()

    return {"documents": [dict(row) for row in documents]}


@app.delete("/documents/{document_id}")
def delete_document(document_id: int):
    with get_db() as conn:
        document = conn.execute(
            "SELECT id FROM documents WHERE id = ?",
            (document_id,)
        ).fetchone()

        if not document:
            raise HTTPException(
                status_code=404,
                detail="Document not found"
            )

        conn.execute(
            "DELETE FROM chunks WHERE document_id = ?",
            (document_id,)
        )

        conn.execute(
            "DELETE FROM documents WHERE id = ?",
            (document_id,)
        )

    return {"message": "Document deleted successfully"}
