"""Local RAG service for catalog.md (ChromaDB + sentence‑transformers).
Optimized to avoid re-parsing markdown if the index already exists.
"""

import re
import shutil
from pathlib import Path
from typing import List, Dict, Optional

# LangChain / Chroma imports
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain.docstore.document import Document

# ---------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------
CATALOG_PATH = Path("app/repositories/catalog.md")
VECTOR_DIR = Path("data/chroma_db")  # Chroma stores data here
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200

# Global embedder instance to avoid reloading model
_embedder = None

def _get_embedder():
    global _embedder
    if _embedder is None:
        _embedder = HuggingFaceEmbeddings(model_name=EMBED_MODEL)
    return _embedder

def _load_catalog() -> str:
    """Read the whole markdown catalog file."""
    if not CATALOG_PATH.exists():
        raise FileNotFoundError(f"Catalog not found at {CATALOG_PATH}")
    return CATALOG_PATH.read_text(encoding="utf-8")

def _extract_details_blocks(md: str) -> List[Document]:
    """Return a list of Document objects – one per <details> block."""
    pattern = re.compile(r"<details>.*?</details>", re.DOTALL)
    blocks = pattern.findall(md)
    docs: List[Document] = []
    for block in blocks:
        # URL – first markdown link inside the block
        url_match = re.search(r"\[.*?\]\((https?://[^)]+)\)", block)
        url = url_match.group(1) if url_match else "unknown"
        # Title – content of <summary>
        title_match = re.search(r"<summary>(.*?)</summary>", block, re.DOTALL)
        title = title_match.group(1).strip() if title_match else "Unnamed"
        # Remove the wrapper tags, keep inner markdown
        clean = re.sub(r"</?details>", "", block)
        clean = re.sub(r"</?summary>", "", clean)
        docs.append(Document(page_content=clean.strip(), metadata={"source": url, "title": title}))
    return docs

def rebuild_index():
    """Force rebuild of the ChromaDB index from catalog.md."""
    print("🔄 Rebuilding RAG index (ChromaDB) from catalog.md...")
    md_text = _load_catalog()
    docs = _extract_details_blocks(md_text)
    
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", " ", ""]
    )
    chunks = splitter.split_documents(docs)
    embedder = _get_embedder()
    
    if VECTOR_DIR.exists():
        shutil.rmtree(VECTOR_DIR)
        
    # Create new Chroma index
    vector_store = Chroma.from_documents(
        documents=chunks, 
        embedding=embedder, 
        persist_directory=str(VECTOR_DIR)
    )
    # Chroma automatically persists, but we can call persist() to be safe in older versions
    # vector_store.persist() 
    print(f"✅ Index saved to {VECTOR_DIR}")
    return vector_store

def get_vector_store():
    """Load existing index or build if missing."""
    embedder = _get_embedder()
    
    if not VECTOR_DIR.exists():
        return rebuild_index()
    
    try:
        return Chroma(persist_directory=str(VECTOR_DIR), embedding_function=embedder)
    except Exception as e:
        print(f"⚠️ Error loading index: {e}. Rebuilding...")
        return rebuild_index()

def get_relevant_chunks(query: str, k: int = 5) -> List[Dict]:
    """Return k most relevant markdown fragments."""
    vector_store = get_vector_store()
    results = vector_store.similarity_search(query, k=k)
    return [
        {
            "title": r.metadata.get("title", "Unnamed"),
            "source": r.metadata.get("source", ""),
            "content": r.page_content,
        }
        for r in results
    ]
