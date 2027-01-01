
import requests
import streamlit as st
from datetime import datetime

# ---------------- CONFIG ----------------

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="ScholarSphere | AI Research Workspace",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background: #0b1020;
    color: #e8edf8;
}

header[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    padding: 2rem 3rem 3rem;
    max-width: 1450px;
}

section[data-testid="stSidebar"] {
    background: #10182b;
    border-right: 1px solid #25304a;
}

section[data-testid="stSidebar"] .block-container {
    padding: 2rem 1.2rem;
}

.brand {
    font-size: 25px;
    font-weight: 800;
    color: #ffffff;
    letter-spacing: -1px;
    margin-bottom: 4px;
}

.brand span {
    color: #8b7cff;
}

.sidebar-sub {
    color: #8290ad;
    font-size: 12px;
    margin-bottom: 30px;
}

.hero {
    background: linear-gradient(115deg, #202b50 0%, #30245f 55%, #402a78 100%);
    border: 1px solid #51458b;
    border-radius: 22px;
    padding: 32px;
    margin-bottom: 28px;
    position: relative;
}

.hero-label {
    color: #c0b8ff;
    font-size: 12px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 2px;
}

.hero h1 {
    color: white;
    font-size: 34px;
    font-weight: 800;
    margin: 12px 0 8px;
    letter-spacing: -1px;
}

.hero p {
    color: #d1d2ee;
    font-size: 15px;
    margin: 0;
}

.section-title {
    color: #f2f4ff;
    font-size: 21px;
    font-weight: 700;
    margin: 25px 0 15px;
}

.metric-card {
    background: #151f35;
    border: 1px solid #293752;
    border-radius: 17px;
    padding: 21px;
    min-height: 125px;
}

.metric-label {
    color: #91a0bd;
    font-size: 13px;
    font-weight: 500;
}

.metric-value {
    color: #ffffff;
    font-size: 30px;
    font-weight: 800;
    margin-top: 10px;
}

.metric-icon {
    font-size: 23px;
    margin-bottom: 8px;
}

.panel {
    background: #151f35;
    border: 1px solid #293752;
    border-radius: 17px;
    padding: 22px;
    margin-bottom: 16px;
}

.panel-title {
    font-size: 17px;
    font-weight: 700;
    color: #f5f6ff;
    margin-bottom: 12px;
}

.muted {
    color: #91a0bd;
    font-size: 13px;
}

.document-card {
    background: #151f35;
    border: 1px solid #293752;
    border-radius: 14px;
    padding: 17px;
    margin-bottom: 12px;
}

.document-name {
    color: #f4f5ff;
    font-weight: 700;
    font-size: 15px;
}

.tag {
    display: inline-block;
    padding: 5px 10px;
    border-radius: 20px;
    background: #292651;
    color: #bdb5ff;
    font-size: 11px;
    font-weight: 700;
}

.stTextInput input, .stTextArea textarea {
    background: #151f35 !important;
    color: white !important;
    border: 1px solid #34415d !important;
    border-radius: 11px !important;
}

.stButton button {
    background: linear-gradient(100deg, #7162ed, #9571f4);
    color: white;
    border: none;
    border-radius: 10px;
    padding: 10px 20px;
    font-weight: 700;
    transition: 0.2s;
}

.stButton button:hover {
    background: linear-gradient(100deg, #897bff, #ad8aff);
    color: white;
    border: none;
}

.stFileUploader {
    background: #151f35;
    border: 1px dashed #6558bd;
    border-radius: 15px;
    padding: 15px;
}

div[data-baseweb="select"] > div {
    background: #151f35;
    border-color: #34415d;
}

.stSlider label, .stRadio label {
    color: #dce3f4 !important;
}

hr {
    border-color: #293752;
}

div[data-testid="stChatMessage"] {
    background: #151f35;
    border: 1px solid #293752;
    border-radius: 14px;
}

footer {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)


# ---------------- HELPERS ----------------

def get_documents():
    try:
        response = requests.get(f"{API_URL}/documents", timeout=10)
        response.raise_for_status()
        data = response.json()

        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            return data.get("documents", data.get("items", []))
        return []

    except requests.RequestException:
        st.error("Backend connection failed. Check that FastAPI is running on port 8000.")
        return []


def metric_card(icon, label, value):
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-icon">{icon}</div>
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
    </div>
    """, unsafe_allow_html=True)


def page_header(title, subtitle):
    st.markdown(f"""
    <div style="margin-bottom:25px">
        <h1 style="color:#f5f6ff;font-size:30px;font-weight:800;margin-bottom:5px">
            {title}
        </h1>
        <p style="color:#91a0bd;font-size:14px">{subtitle}</p>
    </div>
    """, unsafe_allow_html=True)


def show_document(document, show_delete=False):
    doc_id = document.get("id")
    filename = document.get("filename", "Untitled document")

    col1, col2 = st.columns([5, 1])

    with col1:
        st.markdown(f"""
        <div class="document-card">
            <div class="document-name">📄 {filename}</div>
            <div class="muted" style="margin-top:7px">
                Document ID: {doc_id if doc_id is not None else "N/A"}
            </div>
        </div>
        """, unsafe_allow_html=True)

    if show_delete:
        with col2:
            if doc_id is not None and st.button("Delete", key=f"delete_{doc_id}"):
                try:
                    response = requests.delete(
                        f"{API_URL}/documents/{doc_id}", timeout=30
                    )
                    response.raise_for_status()
                    st.success("Document deleted successfully.")
                    st.rerun()
                except requests.RequestException as e:
                    st.error(f"Delete failed: {e}")


# ---------------- SIDEBAR ----------------

with st.sidebar:
    st.markdown(
        '<div class="brand">Scholar<span>Sphere</span> 📚</div>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<div class="sidebar-sub">YOUR AI RESEARCH WORKSPACE</div>',
        unsafe_allow_html=True
    )

    st.markdown("---")
    page = st.radio(
        "WORKSPACE",
        ["Dashboard", "Upload Documents", "Ask AI", "Document Library"],
        label_visibility="visible"
    )

    st.markdown("---")
    st.markdown("**SYSTEM STATUS**")

    try:
        health = requests.get(f"{API_URL}/health", timeout=3)
        if health.ok:
            st.success("● Backend Connected")
        else:
            st.error("● Backend Error")
    except requests.RequestException:
        st.error("● Backend Offline")

    st.markdown("---")
    st.markdown(
        '<div class="muted">ScholarSphere v2.0<br>Built for smarter research.</div>',
        unsafe_allow_html=True
    )


# ---------------- DASHBOARD ----------------

if page == "Dashboard":

    documents = get_documents()

    st.markdown("""
    <div class="hero">
        <div class="hero-label">✦ AI POWERED RESEARCH ASSISTANT</div>
        <h1>Your knowledge, intelligently connected.</h1>
        <p>Upload documents, ask questions, and discover insights from your own research library.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="section-title">Workspace Overview</div>',
                unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)

    with col1:
        metric_card("📚", "Total Documents", len(documents))

    with col2:
        metric_card("🤖", "AI Assistant", "Ready")

    with col3:
        metric_card("🔎", "Search Engine", "BM25 + FTS5")

    st.markdown('<div class="section-title">Quick Actions</div>',
                unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        with st.container(border=True):
            st.markdown("### 📤 Upload Research")
            st.markdown('<p class="muted">Add PDF and TXT files to your knowledge base.</p>',
                        unsafe_allow_html=True)
            if st.button("Go to Upload", use_container_width=True):
                st.session_state["navigation"] = "Upload Documents"
                st.rerun()

    with col2:
        with st.container(border=True):
            st.markdown("### ✨ Ask ScholarSphere")
            st.markdown('<p class="muted">Get answers grounded in your uploaded documents.</p>',
                        unsafe_allow_html=True)
            if st.button("Ask a Question", use_container_width=True):
                st.session_state["navigation"] = "Ask AI"
                st.rerun()

    st.markdown('<div class="section-title">Recent Documents</div>',
                unsafe_allow_html=True)

    if documents:
        for doc in documents[:5]:
            show_document(doc)
    else:
        st.info("Your research library is empty. Upload your first document to get started.")


# ---------------- UPLOAD ----------------

elif page == "Upload Documents":

    page_header("Upload Documents", "Build your personal research knowledge base.")

    st.markdown("""
    <div class="panel">
        <div class="panel-title">📂 Add new documents</div>
        <div class="muted">
            Upload PDF or TXT files. ScholarSphere will extract the text,
            split it into searchable passages, and index the content.
        </div>
    </div>
    """, unsafe_allow_html=True)

    uploaded_file = st.file_uploader(
        "Choose a document",
        type=["pdf", "txt"],
        help="Maximum file size: 20 MB"
    )

    if uploaded_file:
        st.markdown(f"""
        <div class="document-card">
            <div class="document-name">📄 {uploaded_file.name}</div>
            <div class="muted">Size: {uploaded_file.size / 1024:.1f} KB</div>
            <span class="tag">READY TO UPLOAD</span>
        </div>
        """, unsafe_allow_html=True)

        if st.button("Upload to Knowledge Base", use_container_width=True):
            with st.spinner("Processing and indexing your document..."):
                try:
                    response = requests.post(
                        f"{API_URL}/upload",
                        files={
                            "file": (
                                uploaded_file.name,
                                uploaded_file.getvalue(),
                                uploaded_file.type
                            )
                        },
                        timeout=120
                    )
                    response.raise_for_status()
                    st.success("Document uploaded and processed successfully!")
                    st.json(response.json())
                except requests.RequestException as e:
                    st.error(f"Upload failed: {e}")


# ---------------- ASK AI ----------------

elif page == "Ask AI":

    page_header("Ask ScholarSphere", "Chat with your documents and discover insights.")

    documents = get_documents()

    if not documents:
        st.warning("Upload at least one document before asking questions.")
    else:
        st.markdown("""
        <div class="panel">
            <div class="panel-title">✨ Your AI Research Assistant</div>
            <div class="muted">
                Ask questions about your documents. Answers are generated
                from retrieved passages, with source references where available.
            </div>
        </div>
        """, unsafe_allow_html=True)

        if "chat_history" not in st.session_state:
            st.session_state.chat_history = []

        for message in st.session_state.chat_history:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
                if message.get("citations"):
                    with st.expander("View source citations"):
                        st.json(message["citations"])

        question = st.chat_input("Ask something about your documents...")

        with st.container():
            top_k = st.slider(
                "Number of relevant passages",
                min_value=1,
                max_value=10,
                value=5
            )

        if question:
            st.session_state.chat_history.append({
                "role": "user",
                "content": question
            })

            with st.chat_message("user"):
                st.markdown(question)

            with st.chat_message("assistant"):
                with st.spinner("Searching your knowledge base..."):
                    try:
                        response = requests.post(
                            f"{API_URL}/ask",
                            json={"question": question, "top_k": top_k},
                            timeout=120
                        )
                        response.raise_for_status()
                        result = response.json()

                        answer = result.get("answer", "No answer returned.")
                        citations = result.get("citations", [])

                        st.markdown(answer)

                        if citations:
                            with st.expander("📚 View source citations"):
                                st.json(citations)

                        st.session_state.chat_history.append({
                            "role": "assistant",
                            "content": answer,
                            "citations": citations
                        })

                    except requests.RequestException as e:
                        st.error(f"Could not get an answer: {e}")

        if st.button("Clear Conversation"):
            st.session_state.chat_history = []
            st.rerun()


# ---------------- DOCUMENT LIBRARY ----------------

elif page == "Document Library":

    page_header("Document Library", "Manage all your uploaded research files.")

    documents = get_documents()

    search = st.text_input(
        "🔍 Search documents",
        placeholder="Enter a filename..."
    )

    filtered_documents = [
        doc for doc in documents
        if search.lower() in doc.get("filename", "").lower()
    ]

    st.markdown(
        f'<div class="muted">Showing {len(filtered_documents)} of {len(documents)} documents</div>',
        unsafe_allow_html=True
    )

    if filtered_documents:
        for doc in filtered_documents:
            show_document(doc, show_delete=True)
    else:
        st.info("No matching documents found.")

# ---------------- FOOTER ----------------

st.markdown("---")
st.markdown(
    '<div style="text-align:center;color:#687794;font-size:12px;padding:10px">'
    'ScholarSphere · AI Research Workspace · Version 2.0'
    '</div>',
    unsafe_allow_html=True
)
