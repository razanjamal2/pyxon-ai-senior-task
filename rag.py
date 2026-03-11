"""
RAG (Retrieval-Augmented Generation) module.
Indexes search results or URL content into a FAISS vector store,
then retrieves relevant chunks before generating an answer.
"""

import os
import requests
from typing import List
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain.schema import Document


# ── Embedding model (free, runs locally) ─────────────────────────────────────
def get_embeddings():
    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"}
    )


# ── Vector store (in-memory FAISS) ───────────────────────────────────────────
_vector_store = None


def index_documents(texts: List[str], sources: List[str] = None):
    """Split texts into chunks and index them in FAISS."""
    global _vector_store

    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    docs = []
    for i, text in enumerate(texts):
        source = sources[i] if sources else f"doc_{i}"
        chunks = splitter.create_documents([text], metadatas=[{"source": source}])
        docs.extend(chunks)

    if not docs:
        return

    embeddings = get_embeddings()
    if _vector_store is None:
        _vector_store = FAISS.from_documents(docs, embeddings)
    else:
        _vector_store.add_documents(docs)


def retrieve(query: str, k: int = 3) -> str:
    """Retrieve top-k relevant chunks for a query."""
    global _vector_store
    if _vector_store is None:
        return ""
    docs = _vector_store.similarity_search(query, k=k)
    return "\n\n".join(
        f"[Source: {d.metadata.get('source', 'unknown')}]\n{d.page_content}"
        for d in docs
    )


def clear_store():
    """Clear the vector store."""
    global _vector_store
    _vector_store = None


def index_search_results(results: list):
    """Index Tavily search results into the vector store."""
    texts, sources = [], []
    for r in results:
        if isinstance(r, dict) and r.get("content"):
            texts.append(r["content"])
            sources.append(r.get("url", "web"))
    if texts:
        index_documents(texts, sources)


def index_url_content(url: str, content: str):
    """Index fetched URL content into the vector store."""
    index_documents([content], [url])
