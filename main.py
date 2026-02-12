import streamlit as st
from supabase import create_client, Client
import requests
import pdfplumber
import docx
import re
import time
import os
import datetime
import uuid
import logging
import pandas as pd
from pptx import Presentation
from huggingface_hub import InferenceClient

# Setup logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# --- 1. CONFIGURATION & INDUSTRIAL CLARITY DESIGN SYSTEM ---
st.set_page_config(page_title="TONY", page_icon="🔧", layout="wide")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

    /* ============================================
       TONY — Industrial Clarity Design System
       ============================================ */
    :root {
        --slate-core: #0F172A;
        --graphite: #334155;
        --electric-cyan: #06B6D4;
        --safety-amber: #F59E0B;
        --ghost-white: #F8FAFC;
        --slate-700: #1E293B;
        --slate-600: #475569;
        --slate-500: #64748B;
        --border: rgba(248, 250, 252, 0.08);
        --border-hover: rgba(6, 182, 212, 0.3);
        --cyan-glow: 0 0 20px rgba(6, 182, 212, 0.15);
    }

    /* Global */
    .stApp {
        background-color: var(--slate-core) !important;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        color: var(--ghost-white);
    }

    h1, h2, h3, h4, h5, h6 {
        font-family: 'Inter', sans-serif !important;
        color: var(--ghost-white) !important;
        font-weight: 700;
    }

    p, span, label, div {
        font-family: 'Inter', sans-serif;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: var(--graphite) !important;
        border-right: 1px solid var(--border);
    }

    [data-testid="stSidebar"] hr {
        margin: 20px 0;
        border-color: rgba(248, 250, 252, 0.08) !important;
    }

    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] label {
        color: var(--ghost-white) !important;
    }

    /* Sidebar Buttons */
    [data-testid="stSidebar"] .stButton > button {
        background-color: transparent;
        color: var(--slate-500);
        border: none;
        text-align: left;
        padding-left: 12px;
        font-weight: 500;
        font-family: 'Inter', sans-serif;
        transition: all 0.2s ease;
    }

    [data-testid="stSidebar"] .stButton > button:hover {
        background-color: rgba(6, 182, 212, 0.08);
        color: var(--electric-cyan);
    }

    [data-testid="stSidebar"] .stButton > button[kind="primary"] {
        background-color: rgba(6, 182, 212, 0.12);
        color: var(--electric-cyan) !important;
        font-weight: 600;
    }

    /* Input Fields */
    .stTextInput > div > div > input,
    .stTextArea textarea,
    .stSelectbox > div > div,
    .stChatInput > div > div > textarea {
        background-color: var(--slate-700) !important;
        border: 1px solid var(--border) !important;
        border-radius: 12px;
        color: var(--ghost-white) !important;
        font-family: 'Inter', sans-serif;
    }

    .stTextInput > div > div > input:focus,
    .stTextArea textarea:focus,
    .stChatInput > div > div > textarea:focus {
        border-color: var(--electric-cyan) !important;
        box-shadow: var(--cyan-glow) !important;
    }

    /* Chat Input — Hero Search Bar */
    .stChatInput {
        border-radius: 16px !important;
    }

    .stChatInput > div {
        background: var(--slate-700) !important;
        border: 1px solid var(--border) !important;
        border-radius: 16px !important;
        transition: all 0.3s ease;
    }

    .stChatInput > div:focus-within {
        border-color: var(--electric-cyan) !important;
        box-shadow: 0 0 30px rgba(6, 182, 212, 0.2), 0 0 60px rgba(6, 182, 212, 0.05) !important;
    }

    .stChatInput > div > div > textarea {
        font-size: 16px !important;
        padding: 14px 18px !important;
    }

    /* Chat Messages */
    [data-testid="stChatMessage"] {
        background-color: transparent;
        border: none;
        padding: 16px 0;
    }

    [data-testid="stChatMessage"] p,
    [data-testid="stChatMessage"] li,
    [data-testid="stChatMessage"] span {
        color: var(--ghost-white) !important;
    }

    /* Code blocks in chat — JetBrains Mono */
    [data-testid="stChatMessage"] code,
    [data-testid="stChatMessage"] pre {
        font-family: 'JetBrains Mono', monospace !important;
        background-color: var(--slate-700) !important;
        color: var(--electric-cyan) !important;
        border-radius: 8px;
        padding: 2px 6px;
        font-size: 13px;
    }

    [data-testid="stChatMessage"] pre {
        padding: 16px !important;
        border: 1px solid var(--border);
    }

    /* Buttons */
    .stButton > button {
        font-family: 'Inter', sans-serif;
        font-weight: 600;
        border-radius: 10px;
        transition: all 0.2s ease;
    }

    .stButton > button[kind="primary"] {
        background-color: var(--electric-cyan) !important;
        color: var(--slate-core) !important;
        border: none;
        font-weight: 700;
    }

    .stButton > button[kind="primary"]:hover {
        background-color: #0891B2 !important;
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(6, 182, 212, 0.3);
    }

    .stButton > button[kind="secondary"] {
        background-color: transparent;
        color: var(--ghost-white) !important;
        border: 1px solid var(--border);
    }

    .stButton > button[kind="secondary"]:hover {
        border-color: var(--electric-cyan);
        color: var(--electric-cyan) !important;
    }

    /* File uploader */
    [data-testid="stFileUploader"] {
        background-color: var(--slate-700);
        border: 2px dashed rgba(6, 182, 212, 0.2);
        border-radius: 12px;
        padding: 16px;
    }

    [data-testid="stFileUploader"]:hover {
        border-color: var(--electric-cyan);
    }

    [data-testid="stFileUploader"] p,
    [data-testid="stFileUploader"] span,
    [data-testid="stFileUploader"] small {
        color: var(--slate-500) !important;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: transparent;
    }

    .stTabs [data-baseweb="tab"] {
        background-color: var(--slate-700);
        border-radius: 10px;
        color: var(--slate-500);
        font-family: 'Inter', sans-serif;
        font-weight: 500;
        border: 1px solid var(--border);
    }

    .stTabs [aria-selected="true"] {
        background-color: rgba(6, 182, 212, 0.12) !important;
        color: var(--electric-cyan) !important;
        border-color: var(--electric-cyan) !important;
    }

    /* Progress bar */
    [data-testid="stProgressBar"] > div > div > div > div {
        background-color: var(--electric-cyan) !important;
    }

    /* Shimmer Loading Animation */
    @keyframes shimmer {
        0% { background-position: -200px 0; }
        100% { background-position: calc(200px + 100%) 0; }
    }

    .shimmer-loader {
        display: flex;
        flex-direction: column;
        gap: 12px;
        padding: 20px 0;
    }

    .shimmer-line {
        height: 14px;
        border-radius: 6px;
        background: linear-gradient(90deg, var(--graphite) 0%, var(--slate-700) 50%, var(--graphite) 100%);
        background-size: 200px 100%;
        animation: shimmer 1.5s ease-in-out infinite;
    }

    .shimmer-line.short { width: 60%; }
    .shimmer-line.medium { width: 80%; }
    .shimmer-line.long { width: 95%; }

    /* Source Cards */
    .source-card {
        background: var(--slate-700);
        border: 1px solid var(--border);
        border-radius: 10px;
        padding: 12px 16px;
        margin-top: 8px;
        transition: all 0.2s ease;
    }

    .source-card:hover {
        border-color: var(--electric-cyan);
        box-shadow: var(--cyan-glow);
    }

    .source-card .source-label {
        font-family: 'JetBrains Mono', monospace;
        font-size: 12px;
        color: var(--electric-cyan);
        font-weight: 500;
    }

    .source-card .source-title {
        font-size: 13px;
        color: var(--ghost-white);
        font-weight: 500;
        margin-top: 4px;
    }

    .sources-wrapper {
        margin-top: 16px;
        padding: 12px 16px;
        background: rgba(6, 182, 212, 0.04);
        border-radius: 12px;
        border: 1px solid rgba(6, 182, 212, 0.08);
    }

    .sources-wrapper details summary {
        font-size: 13px;
        font-weight: 500;
        color: var(--slate-500);
        cursor: pointer;
        list-style: none;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    .sources-wrapper details summary::-webkit-details-marker { display: none; }

    .sources-wrapper details summary::before {
        content: '▶';
        font-size: 10px;
        transition: transform 0.2s ease;
        color: var(--electric-cyan);
    }

    .sources-wrapper details[open] summary::before {
        transform: rotate(90deg);
    }

    .source-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 5px 12px;
        border-radius: 16px;
        font-size: 12px;
        font-weight: 500;
        font-family: 'JetBrains Mono', monospace;
        background: rgba(6, 182, 212, 0.08);
        color: var(--electric-cyan);
        border: 1px solid rgba(6, 182, 212, 0.15);
        margin: 4px;
    }

    .no-sources {
        font-size: 13px;
        color: var(--slate-500);
        font-style: italic;
    }

    /* Confidence Badge */
    .confidence-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 12px;
        border-radius: 16px;
        font-size: 11px;
        font-weight: 600;
        font-family: 'JetBrains Mono', monospace;
        margin-top: 8px;
    }

    .confidence-high {
        background: rgba(34, 197, 94, 0.1);
        color: #22C55E;
        border: 1px solid rgba(34, 197, 94, 0.2);
    }

    .confidence-medium {
        background: rgba(245, 158, 11, 0.1);
        color: var(--safety-amber);
        border: 1px solid rgba(245, 158, 11, 0.2);
    }

    .confidence-low {
        background: rgba(239, 68, 68, 0.1);
        color: #EF4444;
        border: 1px solid rgba(239, 68, 68, 0.2);
    }

    /* Photo upload in chat */
    .photo-upload-zone {
        background: var(--slate-700);
        border: 1px dashed rgba(6, 182, 212, 0.2);
        border-radius: 10px;
        padding: 10px 14px;
        margin-bottom: 8px;
        font-size: 13px;
        color: var(--slate-500);
    }

    /* Scrollbar */
    ::-webkit-scrollbar { width: 6px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: var(--slate-600); border-radius: 10px; }
    ::-webkit-scrollbar-thumb:hover { background: var(--slate-500); }

    /* Animations */
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }

    .element-container, .stChatMessage {
        animation: fadeIn 0.3s ease-out;
    }

    /* Info/Warning/Error */
    .stAlert {
        border-radius: 10px !important;
    }

    /* Greeting */
    .greeting-title {
        font-family: 'Inter', sans-serif;
        font-size: 48px;
        font-weight: 800;
        color: var(--ghost-white) !important;
        letter-spacing: -1.5px;
        margin-bottom: 8px;
    }

    .greeting-subtitle {
        font-size: 18px;
        color: var(--slate-500) !important;
        font-weight: 400;
    }

    /* Login page */
    .login-logo {
        font-family: 'Inter', sans-serif;
        font-size: 80px;
        font-weight: 800;
        color: var(--electric-cyan);
        letter-spacing: -2px;
    }

    .login-subtitle {
        font-size: 20px;
        color: var(--slate-500);
        font-weight: 400;
        line-height: 1.6;
    }

    /* Expander styling */
    .streamlit-expanderHeader {
        background-color: var(--slate-700) !important;
        border-radius: 10px;
        color: var(--ghost-white) !important;
    }
</style>
""", unsafe_allow_html=True)


# --- SECRETS HANDLING ---
def get_secret(key_name):
    """Get secret from environment or Streamlit secrets."""
    if not key_name or not isinstance(key_name, str):
        return None
    if key_name in os.environ:
        value = os.environ[key_name]
        if isinstance(value, str) and value.strip():
            return value.strip()
    try:
        if key_name in st.secrets:
            value = st.secrets[key_name]
            if isinstance(value, str) and value.strip():
                return value.strip()
    except Exception as e:
        logger.warning(f"Error accessing Streamlit secrets for {key_name}: {e}")
    return None

SUPABASE_URL = get_secret("SUPABASE_URL")
SUPABASE_KEY = get_secret("SUPABASE_KEY")
GROQ_API_KEY = get_secret("GROQ_API_KEY")
HF_API_KEY = get_secret("HF_API_KEY")

api_keys_valid = all([
    isinstance(SUPABASE_URL, str) and SUPABASE_URL.strip(),
    isinstance(SUPABASE_KEY, str) and SUPABASE_KEY.strip(),
    isinstance(GROQ_API_KEY, str) and GROQ_API_KEY.strip(),
    isinstance(HF_API_KEY, str) and HF_API_KEY.strip()
])

if not api_keys_valid:
    st.error("❌ Missing or invalid API Keys. Check `.streamlit/secrets.toml`.")
    st.stop()

# --- 2. STATE ---
if "authenticated" not in st.session_state: st.session_state.authenticated = False
if "company_id" not in st.session_state: st.session_state.company_id = None
if "current_chat_id" not in st.session_state: st.session_state.current_chat_id = None
if "view" not in st.session_state: st.session_state.view = "chat"

@st.cache_resource
def init_supabase():
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise ValueError("Supabase URL and key are required")
    return create_client(SUPABASE_URL, SUPABASE_KEY)

supabase = init_supabase()

# --- 3. BACKEND LOGIC ---

from services.agentic.rate_limiter import get_huggingface_limiter

def get_embeddings_batch(texts):
    model_id = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    client = InferenceClient(token=HF_API_KEY)
    clean_texts = [t.replace("\n", " ").strip() for t in texts]
    backoff_times = [2, 4, 8, 16]

    hf_limiter = get_huggingface_limiter()
    hf_limiter.wait_if_needed()

    for wait_time in backoff_times:
        try:
            embeddings = client.feature_extraction(clean_texts, model=model_id)
            if hasattr(embeddings, "tolist"): return embeddings.tolist()
            return embeddings
        except:
            time.sleep(wait_time)
    return None

def sanitize_filename(filename):
    if not filename or not isinstance(filename, str):
        return "unknown_file"
    name = filename[:100].replace(" ", "_")
    name = re.sub(r'[/\\:*?"<>|]', '', name)
    name = re.sub(r'\.\.', '', name)
    name = re.sub(r'[^a-zA-Z0-9._-]', '', name)
    if name.startswith('.'):
        name = 'file_' + name[1:] if len(name) > 1 else 'file'
    return name or "unknown_file"

def normalize_query(query):
    return query.strip().lower()

def extract_text_from_pdf(file):
    text = ""
    try:
        with pdfplumber.open(file) as pdf:
            for page in pdf.pages:
                tables = page.extract_tables()
                if tables:
                    for table in tables:
                        clean_table = [[(str(cell) if cell else "").replace("\n", " ") for cell in row] for row in table]
                        if clean_table:
                            try:
                                header = "| " + " | ".join(clean_table[0]) + " |"
                                sep = "| " + " | ".join(["---"] * len(clean_table[0])) + " |"
                                body = "\n".join(["| " + " | ".join(row) + " |" for row in clean_table[1:]])
                                text += f"\n{header}\n{sep}\n{body}\n\n"
                            except: pass
                page_text = page.extract_text()
                if page_text: text += page_text + "\n"
    except: return ""
    return text

def extract_text_from_excel(file) -> str:
    try:
        file.seek(0)
        dfs = pd.read_excel(file, sheet_name=None, engine='openpyxl')
        text_parts = []
        for sheet_name, df in dfs.items():
            text_parts.append(f"## Sheet: {sheet_name}\n")
            if not df.empty:
                text_parts.append(df.to_markdown(index=False))
        return "\n\n".join(text_parts)
    except Exception as e:
        logger.warning(f"Excel extraction failed: {e}")
        return ""

def extract_text_from_pptx(file) -> str:
    try:
        file.seek(0)
        prs = Presentation(file)
        text_parts = []
        for slide_num, slide in enumerate(prs.slides, 1):
            slide_text = [f"## Slide {slide_num}"]
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_text.append(shape.text.strip())
            text_parts.append("\n".join(slide_text))
        return "\n\n".join(text_parts)
    except Exception as e:
        logger.warning(f"PPTX extraction failed: {e}")
        return ""

def extract_file_metadata(file) -> dict:
    meta = {"title": file.name, "created_date": None, "author": None}
    try:
        file.seek(0)
        fname_lower = file.name.lower()
        if fname_lower.endswith(".docx"):
            doc = docx.Document(file)
            props = doc.core_properties
            meta["author"] = props.author if props.author else None
            meta["title"] = props.title if props.title else file.name
        elif fname_lower.endswith(".pptx"):
            prs = Presentation(file)
            props = prs.core_properties
            meta["author"] = props.author if props.author else None
            meta["title"] = props.title if props.title else file.name
        elif fname_lower.endswith(".pdf"):
            with pdfplumber.open(file) as pdf:
                md = pdf.metadata
                if md:
                    meta["author"] = md.get("Author")
                    meta["title"] = md.get("Title") if md.get("Title") else file.name
    except: pass
    file.seek(0)
    return meta

def extract_text_and_metadata(file):
    text = ""
    file_metadata = {"title": sanitize_filename(file.name)}
    ext = file.name.lower().split('.')[-1]
    if ext == "pdf":
        file_metadata = extract_file_metadata(file)
        text = extract_text_from_pdf(file)
    elif ext == "docx":
        file_metadata = extract_file_metadata(file)
        doc = docx.Document(file)
        text = "\n".join([p.text for p in doc.paragraphs])
    elif ext == "xlsx":
        text = extract_text_from_excel(file)
    elif ext == "pptx":
        file_metadata = extract_file_metadata(file)
        text = extract_text_from_pptx(file)
    else:
        return "", file_metadata, ext
    return text, file_metadata, ext

def get_mime_type_for_extension(ext: str) -> str:
    if ext == "pdf": return "application/pdf"
    if ext == "docx": return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    if ext == "xlsx": return "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    if ext == "pptx": return "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    return "application/octet-stream"

def recursive_chunk_text(text: str, chunk_size: int = 800, overlap: int = 150) -> list:
    if not text: return []
    paragraphs = text.split("\n\n")
    chunks = []
    current_chunk = ""
    for para in paragraphs:
        para = para.strip()
        if not para: continue
        if len(current_chunk) + len(para) + 2 < chunk_size:
            current_chunk += para + "\n\n"
        else:
            if current_chunk: chunks.append(current_chunk.strip())
            if len(para) > chunk_size:
                parts = [para[i:i+chunk_size] for i in range(0, len(para), chunk_size-overlap)]
                chunks.extend(parts)
                current_chunk = ""
            else:
                current_chunk = para + "\n\n"
    if current_chunk.strip(): chunks.append(current_chunk.strip())
    return chunks


# --- DATABASE OPERATIONS ---

def register_document(filename, company_id, metadata=None):
    try:
        doc_data = {"company_id": company_id, "filename": filename, "is_active": True}
        if metadata:
            if metadata.get("title"): doc_data["title"] = metadata.get("title")
            if metadata.get("author"): doc_data["author"] = metadata.get("author")
        supabase.table("documents").insert(doc_data).execute()
        return True
    except Exception as e:
        logger.error(f"Failed to register document {filename}: {e}")
        return False

def check_if_document_exists(filename, company_id):
    try:
        res = supabase.table("documents").select("id").eq("company_id", company_id).eq("filename", filename).execute()
        return len(res.data) > 0
    except: return False

def get_all_documents(company_id):
    try:
        result = supabase.table("documents").select("*").eq("company_id", company_id).order('is_active', desc=True).order('created_at', desc=True).execute()
        return result.data
    except Exception as e:
        logger.error(f"Failed to fetch documents: {e}")
        return []

def get_chunk_counts(company_id):
    if not company_id or not isinstance(company_id, str):
        return {}
    try:
        docs = supabase.table("documents").select("filename").eq("company_id", company_id).execute()
        if not docs or not docs.data:
            return {}
        filenames = [doc['filename'] for doc in docs.data if isinstance(doc, dict) and 'filename' in doc]
        chunk_counts = {}
        for filename in filenames:
            if not filename or not isinstance(filename, str):
                continue
            result = supabase.table("document_chunks").select("id", count="exact").eq(
                "metadata->>filename", filename
            ).execute()
            chunk_counts[filename] = result.count if hasattr(result, 'count') and result.count else 0
        return chunk_counts
    except Exception as e:
        logger.error(f"Failed to get chunk counts: {e}")
        return {}

def toggle_document_status(filename, company_id, current_status):
    try:
        supabase.table("documents").update({"is_active": not current_status}).eq("company_id", company_id).eq("filename", filename).execute()
        return True
    except: return False

def delete_document(filename, company_id):
    try:
        supabase.table("documents").delete().eq("company_id", company_id).eq("filename", filename).execute()
        supabase.table("document_chunks").delete().eq("metadata->>company_id", company_id).eq("metadata->>filename", filename).execute()
        try: supabase.storage.from_("documents").remove([f"{company_id}/{filename}"])
        except: pass
        return True
    except: return False

def process_and_store_document(file, company_id, force_overwrite=False):
    """Process and store document with support for PDF, DOCX, XLSX, PPTX."""
    if not file or not hasattr(file, 'name') or not hasattr(file, 'size'):
        return "error"

    MAX_FILE_SIZE = 50 * 1024 * 1024
    if file.size > MAX_FILE_SIZE:
        return "error"

    clean_name = sanitize_filename(file.name)

    if check_if_document_exists(clean_name, company_id):
        if not force_overwrite:
            return "exists"
        else:
            delete_document(clean_name, company_id)

    text = ""
    file_metadata = {"title": clean_name}
    try:
        text, file_metadata, ext = extract_text_and_metadata(file)
        if ext not in {"pdf", "docx", "xlsx", "pptx"}:
            return "unsupported"
    except Exception as e:
        logger.error(f"Extraction failed for {clean_name}: {e}")
        return "error"

    if not text or len(text.strip()) < 10:
        return "empty"

    # Visual RAG: Extract and describe images from manuals
    try:
        from services.vision_service import get_visual_context
        file.seek(0)
        visual_context = get_visual_context(file, GROQ_API_KEY, max_images=35)
        if visual_context:
            text = text + visual_context
            logger.info(f"Added visual context: {len(visual_context)} chars")
    except Exception as e:
        logger.warning(f"Visual context extraction failed (non-critical): {e}")

    # Upload to storage
    try:
        file.seek(0)
        safe_company_id = re.sub(r'[^\w\-]', '_', company_id)
        mime_type = get_mime_type_for_extension(ext)
        supabase.storage.from_("documents").upload(
            f"{safe_company_id}/{clean_name}",
            file.read(),
            {"upsert": "true", "contentType": mime_type}
        )
    except Exception as e:
        logger.warning(f"Storage upload failed (non-critical): {e}")

    # Chunk and embed
    chunks = recursive_chunk_text(text)
    chunks_stored = 0

    for i in range(0, len(chunks), 20):
        batch = chunks[i:i+20]
        vectors = get_embeddings_batch(batch)
        if not vectors:
            continue

        payload = []
        for j, vec in enumerate(vectors):
            if isinstance(vec, list) and len(vec) > 300:
                payload.append({
                    "content": batch[j],
                    "metadata": {
                        "company_id": company_id, "filename": clean_name, "is_active": True,
                        "title": file_metadata.get("title"), "author": file_metadata.get("author")
                    },
                    "embedding": vec
                })

        if payload:
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    supabase.table("document_chunks").insert(payload).execute()
                    chunks_stored += len(payload)
                    break
                except Exception as e:
                    if attempt == max_retries - 1:
                        logger.error(f"FAILED after {max_retries} attempts for batch {i}: {e}")
                    else:
                        time.sleep(2 ** (attempt + 1))

    if register_document(clean_name, company_id, file_metadata):
        return "success"
    return "error"


# --- INTELLIGENT SEARCH ---
def get_relevant_context(query, company_id):
    normalized_query = normalize_query(query)

    try:
        expansion_prompt = (
            f"You are a search optimizer for technical manuals. User Query: '{normalized_query}'. "
            f"Generate a boolean search string with: "
            f"1. English, Dutch, French, and German translations. "
            f"2. Technical synonyms (e.g., 'motor' = 'engine' = 'Antrieb'). "
            f"Output ONLY the terms separated by ' OR '."
        )

        models = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
        search_query = normalized_query
        for model in models:
            resp = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                json={"model": model, "messages": [{"role": "user", "content": expansion_prompt}], "temperature": 0.1, "max_tokens": 100},
                timeout=10
            )
            if resp.status_code == 200:
                search_query = resp.json()['choices'][0]['message']['content']
                break
            elif resp.status_code == 429: continue
            else: break
    except: pass

    vectors = get_embeddings_batch([normalized_query])
    if not vectors: return "", []

    try:
        params = {"query_embedding": vectors[0], "match_threshold": 0.15, "match_count": 15, "filter_company_id": company_id, "query_text": search_query}
        res = supabase.rpc("match_documents_hybrid", params).execute()
        context_str = ""
        sources = []
        for m in res.data:
            context_str += f"-- SOURCE: {m['metadata']['filename']} --\n{m['content']}\n\n"
            if m['metadata']['filename'] not in sources: sources.append(m['metadata']['filename'])
        return context_str, sources
    except: return "", []


def ask_groq(context, history, query):
    """Ask Groq LLM with technician-optimized system prompt."""
    system_prompt = """You are Tony, an expert technician assistant powered by AI.

You help technicians diagnose issues, find repair procedures, and answer technical questions
using their uploaded equipment manuals, service guides, and technical documentation.

CRITICAL RULES:
1. LANGUAGE: Always respond in the SAME LANGUAGE as the user's query.
   - Dutch query → Dutch response
   - English query → English response
   - French query → French response

2. SOURCES: Answer based ONLY on the provided CONTEXT from the manuals.
   - Cite using the exact filename (e.g., "according to pump_manual_v3.pdf")
   - If combining info from multiple manuals, cite all of them
   - Do NOT cite documents that don't contain relevant info

3. HONESTY: If the manuals don't contain the answer, say:
   "I couldn't find this in your uploaded manuals. Consider checking [specific manual type] or contacting the manufacturer."

4. FORMAT:
   - Use numbered steps for repair procedures
   - Use tables for specifications and part lists
   - Use `code blocks` for error codes, part numbers, and serial numbers
   - Use **bold** for warnings and critical steps

5. SAFETY: ⚠️ Always include safety warnings when procedures involve:
   - Electrical work (lockout/tagout)
   - Pressurized systems
   - Heavy lifting
   - Hazardous materials
   - Hot surfaces

6. PHOTO ANALYSIS: When the user provides a photo description, cross-reference it with manual content to:
   - Identify the equipment or component
   - Diagnose visible issues
   - Suggest repair procedures from the manuals"""

    messages = [{"role": "system", "content": system_prompt}]
    for msg in history[-4:]: messages.append({"role": msg["role"], "content": msg["content"]})
    if context: messages.append({"role": "user", "content": f"CONTEXT (from uploaded manuals):\n{context}"})
    messages.append({"role": "user", "content": query})

    models = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
    for model in models:
        try:
            resp = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                json={"model": model, "messages": messages, "temperature": 0.1},
                timeout=30
            )
            if resp.status_code == 200: return resp.json()['choices'][0]['message']['content']
            elif resp.status_code == 429: continue
        except: pass
    return "⚠️ Service currently limited. Please try again."


# --- CHAT HISTORY & PERSISTENCE ---

def load_chat_history(chat_id):
    try: return supabase.table("messages").select("*").eq("chat_id", chat_id).order("created_at").execute().data
    except: return []

def save_message(chat_id, role, content, company_id, sources=None):
    try:
        import json
        sources_data = sources if sources is not None else []

        # Ensure sources is a list of strings
        if isinstance(sources_data, list):
            sources_for_db = sources_data
        else:
            sources_for_db = []

        try:
            json.dumps(sources_for_db)
        except (TypeError, ValueError):
            sources_for_db = []

        supabase.table("messages").insert({
            "chat_id": chat_id,
            "role": role,
            "content": content,
            "sources": sources_for_db,
            "company_id": company_id
        }).execute()
    except Exception as e:
        logger.error(f"Failed to save message: {e}")
        pass

def get_recent_chats(company_id):
    try:
        res = supabase.table("messages").select("chat_id, content, created_at").eq("company_id", company_id).order("created_at", desc=True).limit(50).execute()
        seen_ids = set()
        unique_chats = []
        for msg in res.data:
            if msg['chat_id'] not in seen_ids:
                seen_ids.add(msg['chat_id'])
                unique_chats.append({"id": msg['chat_id'], "title": msg['content'][:30] + "..."})
        return unique_chats[:10]
    except: return []

def delete_chat(chat_id, company_id):
    try:
        supabase.table("messages").delete().eq("chat_id", chat_id).eq("company_id", company_id).execute()
        return True
    except: return False


def get_dynamic_greeting():
    hour = datetime.datetime.now().hour
    if 5 <= hour < 12: return "Good morning."
    elif 12 <= hour < 17: return "Good afternoon."
    elif 17 <= hour < 21: return "Good evening."
    else: return "Hello."


# --- SOURCE DISPLAY ---
def render_sources_html(sources) -> str:
    """Render source manuals as styled pills."""
    if not sources:
        return '<div class="sources-wrapper"><div class="no-sources">💭 No manual sources referenced</div></div>'

    # Handle legacy formats
    if isinstance(sources, dict):
        all_sources = []
        for key in sources:
            if isinstance(sources[key], list):
                all_sources.extend(sources[key])
        sources = all_sources

    if isinstance(sources, list) and len(sources) == 1 and isinstance(sources[0], dict):
        sources = list(sources[0].values())
        if sources and isinstance(sources[0], list):
            sources = sources[0]

    if not isinstance(sources, list):
        return '<div class="sources-wrapper"><div class="no-sources">💭 No manual sources referenced</div></div>'

    # Filter to strings only
    sources = [s for s in sources if isinstance(s, str)]
    if not sources:
        return '<div class="sources-wrapper"><div class="no-sources">💭 No manual sources referenced</div></div>'

    pills = ''.join([f'<span class="source-pill">📄 {s}</span>' for s in sources])

    if len(sources) == 1:
        return f'<div class="sources-wrapper">{pills}</div>'

    return f'<div class="sources-wrapper"><details><summary>📚 {len(sources)} manuals referenced</summary><div style="display:flex;flex-wrap:wrap;gap:4px;margin-top:10px;">{pills}</div></details></div>'


# --- UI PAGES ---
def render_sidebar():
    with st.sidebar:
        st.markdown('<div style="display: flex; justify-content: center; align-items: center; height: 80px; margin-bottom: 24px;"><span style="font-family: Inter, sans-serif; font-size: 48px; font-weight: 800; color: #06B6D4; letter-spacing: -1.5px;">Tony</span></div>', unsafe_allow_html=True)

        st.markdown("---")

        st.markdown("### Menu")
        if st.button("◉  Chat", use_container_width=True, type="primary" if st.session_state.view == "chat" else "secondary"):
            st.session_state.view = "chat"; st.rerun()
        if st.button("◎  Manuals", use_container_width=True, type="primary" if st.session_state.view == "documents" else "secondary"):
            st.session_state.view = "documents"; st.rerun()

        st.markdown("---")

        if st.session_state.view == "chat":
            if st.button("＋  New Chat", use_container_width=True, type="secondary"):
                create_new_chat(); st.rerun()

            st.markdown("### Recent Chats")
            recent = get_recent_chats(st.session_state.company_id)
            if not recent:
                st.caption("No conversations yet")
            else:
                for chat in recent:
                    is_active = st.session_state.current_chat_id == chat['id']
                    with st.container():
                        col1, col2 = st.columns([6, 1])
                        with col1:
                            btn_type = "primary" if is_active else "secondary"
                            if st.button(f"{chat['title']}", key=f"chat_{chat['id']}", use_container_width=True, type=btn_type):
                                st.session_state.current_chat_id = chat['id']
                                st.rerun()
                        with col2:
                            if st.button("×", key=f"del_{chat['id']}"):
                                delete_chat(chat['id'], st.session_state.company_id)
                                if st.session_state.current_chat_id == chat['id']: create_new_chat()
                                st.rerun()

        st.markdown("---")
        if st.button("↪  Sign Out", use_container_width=True):
            st.session_state.clear(); st.rerun()


def create_new_chat(): st.session_state.current_chat_id = str(uuid.uuid4())


def handle_query(query, uploaded_image=None):
    """Process a query, optionally with an uploaded photo."""
    save_message(st.session_state.current_chat_id, "user", query, st.session_state.company_id)
    with st.chat_message("user", avatar="👤"):
        st.write(query)
        if uploaded_image:
            st.image(uploaded_image, width=300, caption="Uploaded photo")

    with st.chat_message("assistant", avatar="🔧"):
        msg_placeholder = st.empty()
        # Shimmer skeleton loader
        shimmer_html = '''
        <div class="shimmer-loader">
            <div class="shimmer-line long"></div>
            <div class="shimmer-line medium"></div>
            <div class="shimmer-line short"></div>
            <div style="font-size: 13px; color: #64748B; margin-top: 4px; font-family: Inter, sans-serif;">
                🔧 Tony is searching your manuals...
            </div>
        </div>
        '''
        msg_placeholder.markdown(shimmer_html, unsafe_allow_html=True)

        history = load_chat_history(st.session_state.current_chat_id)

        # If photo uploaded, describe it with vision service
        photo_context = ""
        if uploaded_image:
            try:
                from services.vision_service import describe_image
                image_bytes = uploaded_image.getvalue()
                photo_prompt = """Analyze this photo from a technician. Identify:
1. Equipment type, model, and visible part/serial numbers
2. Any visible damage, wear, or anomalies
3. Error codes or warning indicators
4. Current state of the equipment

Be specific and technical."""
                photo_description = describe_image(image_bytes, GROQ_API_KEY, prompt=photo_prompt)
                photo_context = f"\n\n=== PHOTO ANALYSIS ===\n{photo_description}\n"
                logger.info(f"Photo analysis: {len(photo_description)} chars")
            except Exception as e:
                logger.warning(f"Photo analysis failed: {e}")

        # RAG Pipeline
        from services.rag_controller import get_context_with_strategy
        import asyncio
        context, sources = asyncio.run(get_context_with_strategy(
            raw_query=query,
            company_id=st.session_state.company_id,
            supabase=supabase,
            groq_api_key=GROQ_API_KEY,
            get_embeddings_fn=get_embeddings_batch,
            hf_api_key=HF_API_KEY,
            top_k=10
        ))

        # Append photo context
        if photo_context:
            context = photo_context + "\n" + context

        response = ask_groq(context, history, query)

        save_message(st.session_state.current_chat_id, "assistant", response, st.session_state.company_id, sources)
        msg_placeholder.empty()
        st.markdown(response)

        # Source display
        st.markdown(render_sources_html(sources), unsafe_allow_html=True)

        # Confidence scoring
        from services.agentic.confidence import calculate_confidence, format_confidence_html
        confidence = calculate_confidence(
            sources_count=len(sources) if isinstance(sources, list) else 0,
            context_length=len(context) if context else 0,
            response_length=len(response) if response else 0
        )
        st.markdown(format_confidence_html(confidence), unsafe_allow_html=True)

    st.rerun()


def chat_page():
    if not st.session_state.current_chat_id: create_new_chat()
    history = load_chat_history(st.session_state.current_chat_id)

    if not history:
        greeting = get_dynamic_greeting()
        st.markdown(f"""
        <div style="text-align: center; margin-top: 80px; margin-bottom: 48px;">
            <h1 class="greeting-title">{greeting}</h1>
            <p class="greeting-subtitle">Ask Tony anything about your equipment manuals.</p>
        </div>
        """, unsafe_allow_html=True)

    for msg in history:
        with st.chat_message(msg["role"], avatar="🔧" if msg["role"] == "assistant" else "👤"):
            st.write(msg["content"])
            if msg["role"] == "assistant":
                sources = msg.get("sources", []) or []
                st.markdown(render_sources_html(sources), unsafe_allow_html=True)

    # Photo upload area
    uploaded_image = st.file_uploader(
        "📸 Upload a photo of equipment for analysis",
        type=["jpg", "jpeg", "png", "webp"],
        key="chat_photo_upload",
        label_visibility="collapsed"
    )

    if uploaded_image:
        st.image(uploaded_image, width=200, caption="Photo ready for analysis")

    if prompt := st.chat_input("Ask Tony about your manuals..."):
        handle_query(prompt, uploaded_image)


def documents_page():
    st.markdown("""
    <div style="margin-bottom: 32px;">
        <h1 style="font-family: 'Inter', sans-serif; font-size: 48px; font-weight: 800; color: #F8FAFC;">Equipment Manuals</h1>
        <p style="color: #64748B; font-size: 16px;">Upload your service manuals, technical guides, and documentation. Tony will search through them to answer your questions.</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns([1, 1], gap="large")

    with col1:
        st.markdown("### Upload Manuals")
        uploaded_files = st.file_uploader(
            "PDF, Word, Excel, PPTX",
            type=["pdf", "docx", "xlsx", "pptx"],
            accept_multiple_files=True,
            key="manual_uploader"
        )

        c_check, c_btn = st.columns([1, 1])
        with c_check:
            force_overwrite = st.checkbox("Overwrite existing?", key="overwrite_check")
        with c_btn:
            if uploaded_files and st.button("Start Indexing", type="primary", use_container_width=True, key="index_btn"):
                results = {"success": 0, "exists": 0, "error": 0}
                progress_bar = st.progress(0)
                status = st.empty()

                for idx, f in enumerate(uploaded_files):
                    status.text(f"Indexing {f.name}...")
                    res = process_and_store_document(f, st.session_state.company_id, force_overwrite)
                    if res == "success": results["success"] += 1
                    elif res == "exists": results["exists"] += 1
                    else: results["error"] += 1
                    progress_bar.progress((idx + 1) / len(uploaded_files))

                status.empty()
                progress_bar.empty()
                if results["success"] > 0:
                    st.success(f"✅ {results['success']} manual(s) indexed successfully.")
                if results["exists"] > 0:
                    st.info(f"ℹ️ {results['exists']} manual(s) already existed.")
                if results["error"] > 0:
                    st.error(f"❌ {results['error']} manual(s) failed to process.")
                time.sleep(1)
                st.rerun()

    with col2:
        docs = get_all_documents(st.session_state.company_id)
        chunk_counts = get_chunk_counts(st.session_state.company_id)
        missing_chunks = sum(1 for doc in docs if chunk_counts.get(doc['filename'], 0) == 0)

        st.markdown(f"### Indexed Manuals ({len(docs)})")
        if missing_chunks > 0:
            st.warning(f"⚠️ {missing_chunks} manual(s) have no searchable chunks. Re-upload with 'Overwrite existing?' checked.")

        if not docs:
            st.info("No manuals indexed yet. Upload your first equipment manual to get started.")
        else:
            for doc in docs:
                chunks = chunk_counts.get(doc['filename'], 0)
                status_icon = "🟢" if doc['is_active'] else "⚪"
                chunk_warning = " ⚠️" if chunks == 0 else ""
                file_ext = doc['filename'].split('.')[-1].upper()
                display_name = doc['filename'][:37] + "..." if len(doc['filename']) > 40 else doc['filename']

                col_status, col_name, col_chunks, col_toggle, col_delete = st.columns([0.5, 3.5, 0.8, 0.5, 0.5])
                with col_status:
                    st.markdown(f"<div style='padding-top: 8px;'>{status_icon}</div>", unsafe_allow_html=True)
                with col_name:
                    st.markdown(f'''
                    <div style="display: flex; align-items: center; gap: 8px; padding: 8px 0;">
                        <span style="font-weight: 600; color: #06B6D4; font-family: JetBrains Mono, monospace; font-size: 12px;">{file_ext}</span>
                        <span title="{doc['filename']}" style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: #F8FAFC;">{display_name}</span>
                    </div>
                    ''', unsafe_allow_html=True)
                with col_chunks:
                    chunk_color = "#EF4444" if chunks == 0 else "#64748B"
                    st.markdown(f'''
                    <div style="padding: 8px 0; font-size: 12px; color: {chunk_color}; font-family: JetBrains Mono, monospace;">
                        {chunks} chunks{chunk_warning}
                    </div>
                    ''', unsafe_allow_html=True)
                with col_toggle:
                    if st.button("⏸" if doc['is_active'] else "▶", key=f"pause_{doc['id']}", help="Pause/Resume"):
                        toggle_document_status(doc['filename'], st.session_state.company_id, doc['is_active'])
                        st.rerun()
                with col_delete:
                    if st.button("🗑", key=f"del_doc_{doc['id']}", help="Delete"):
                        delete_document(doc['filename'], st.session_state.company_id)
                        st.rerun()
                st.markdown("<hr style='margin: 4px 0; border: none; border-top: 1px solid rgba(248,250,252,0.06);'>", unsafe_allow_html=True)


# --- AUTHENTICATION ---
def handle_login():
    pw = st.session_state.get("login_password", "")
    if not pw:
        st.session_state.login_error = "Please enter an access code"
        return
    try:
        res = supabase.table('clients').select("*").eq('access_code', pw).execute()
        if res.data:
            st.session_state.authenticated = True
            st.session_state.company_id = res.data[0]['company_id']
            st.session_state.view = "chat"
            st.session_state.login_error = None
        else: st.session_state.login_error = "Invalid Code"
    except: st.session_state.login_error = "Connection Error"

def login_page():
    if "login_error" not in st.session_state: st.session_state.login_error = None
    st.markdown("<br><br>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("""
        <div style="text-align: center; margin-bottom: 48px;">
            <div class="login-logo">Tony</div>
            <p class="login-subtitle">Your Intelligent<br><em style="color: #06B6D4;">Technician Assistant</em></p>
        </div>
        """, unsafe_allow_html=True)

        pw = st.text_input("Access Code", type="password", key="login_password")
        st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
        if st.button("Sign In", use_container_width=True, type="primary", on_click=handle_login):
            if st.session_state.authenticated: st.rerun()

        if st.session_state.login_error: st.error(st.session_state.login_error)


# --- APP ENTRY ---
if not st.session_state.authenticated:
    login_page()
else:
    render_sidebar()
    if st.session_state.view == "chat": chat_page()
    elif st.session_state.view == "documents": documents_page()
