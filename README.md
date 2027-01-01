

\# ScholarSphere 📚

\### AI-Powered Document Research Assistant



ScholarSphere is a Retrieval-Augmented Generation (RAG)-inspired document assistant that allows users to upload PDF and TXT documents, ask questions, and retrieve relevant information with source references.



\## Features

\- PDF and TXT document uploads

\- Automatic text extraction and preprocessing

\- Text chunking with overlapping passages

\- SQLite FTS5 full-text indexing

\- BM25-based document retrieval

\- Question answering with source citations

\- Document management and deletion

\- Interactive Streamlit dashboard

\- FastAPI backend



\## Tech Stack

\- Python

\- FastAPI

\- Streamlit

\- SQLite

\- SQLite FTS5

\- BM25

\- PyPDF



\## Architecture



1\. User uploads PDF or TXT documents.

2\. Backend extracts and cleans document text.

3\. Documents are divided into overlapping chunks.

4\. Chunks are indexed using SQLite FTS5.

5\. BM25 ranks relevant passages for a question.

6\. The system generates an extractive answer with source references.

7\. Streamlit displays the results.



\## Project Structure



```text

ScholarSphere/

├── backend/

│   └── app/

│       ├── \_\_init\_\_.py

│       └── main.py

├── data/

├── uploads/

├── app.py

├── requirements.txt

└── README.md

```



\## Installation



Clone the repository:



```bash

git clone YOUR\_REPOSITORY\_URL

cd ScholarSphere

```



Create a virtual environment:



```bash

python -m venv venv

```



Activate it on Windows:



```powershell

.\\venv\\Scripts\\Activate.ps1

```



Install dependencies:



```bash

pip install -r requirements.txt

```



\## Run the Application



Start FastAPI:



```bash

uvicorn backend.app.main:app --reload

```



Start Streamlit in another terminal:



```bash

streamlit run app.py

```



Open the application:



http://localhost:8501



API documentation:



http://127.0.0.1:8000/docs



\## Note

This implementation uses extractive question answering with lexical retrieval through SQLite FTS5 and BM25. It does not currently use a generative LLM or vector database.

