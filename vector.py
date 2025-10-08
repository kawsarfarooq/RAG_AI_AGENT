# vector.py
import os, logging
from typing import List
from dotenv import load_dotenv

# --- Disable telemetry/log noise BEFORE importing Chroma ---
os.environ["ANONYMIZED_TELEMETRY"] = "false"
os.environ["CHROMA_TELEMETRY_ENABLED"] = "false"
os.environ["CHROMA_SENTRY_ENABLED"] = "false"
os.environ["SENTRY_DSN"] = ""
os.environ["CHROMA_OTEL_EXPORTER"] = "none"
os.environ["OTEL_SDK_DISABLED"] = "true"

logging.getLogger("chromadb.telemetry").setLevel(logging.ERROR)
logging.getLogger("chromadb").setLevel(logging.ERROR)
logging.getLogger("chromadb.query").setLevel(logging.ERROR)

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from langchain_community.embeddings import HuggingFaceEmbeddings

load_dotenv()

DATA_DIR = os.getenv("DATA_DIR", "./data")
DB_DIR = os.getenv("CHROMA_DIR", "./chroma_rag_db")
TOP_K = int(os.getenv("TOP_K", "5"))

# Use FREE local embeddings (no API key needed)
print("🔄 Loading local embeddings model...")
embeddings = HuggingFaceEmbeddings(
    model_name="all-MiniLM-L6-v2",  # Lightweight and fast
    model_kwargs={'device': 'cpu'},
    encode_kwargs={'normalize_embeddings': False}
)
print("✅ Local embeddings loaded!")

# Index on first run
add_documents = not os.path.exists(DB_DIR)
os.makedirs(DATA_DIR, exist_ok=True)

def _load_docs_from_folder(folder: str) -> List[Document]:
    docs: List[Document] = []
    for fname in sorted(os.listdir(folder)):
        path = os.path.join(folder, fname)
        if not os.path.isfile(path):
            continue
        lower = fname.lower()
        try:
            if lower.endswith((".txt", ".md")):
                ds = TextLoader(path, encoding="utf-8").load()
            elif lower.endswith(".pdf"):
                ds = PyPDFLoader(path).load()
            else:
                continue
            for d in ds:
                d.metadata["source"] = fname
            docs.extend(ds)
        except Exception as e:
            print(f"⚠️ Failed to load {fname}: {e}")
            continue
    return docs

# Create/load Chroma store
vector_store = Chroma(
    collection_name="local_rag_documents",
    persist_directory=DB_DIR,
    embedding_function=embeddings,
)

if add_documents:
    print(f"🔍 Indexing documents from: {DATA_DIR}")
    docs = _load_docs_from_folder(DATA_DIR)
    if not docs:
        print("⚠️ No .txt/.md/.pdf files found in data directory.")
    else:
        ids = [f"{d.metadata.get('source','doc')}-{i}" for i, d in enumerate(docs)]
        vector_store.add_documents(documents=docs, ids=ids)
        print(f"✅ Indexed {len(docs)} documents into {DB_DIR}")

# Public retriever used by main.py
retriever = vector_store.as_retriever(search_kwargs={"k": TOP_K})
