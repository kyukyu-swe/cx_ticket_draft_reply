"""
ChromaDB vector store setup for the CX KB.
Run once (idempotent): python -m vector_store.setup
"""

from __future__ import annotations

import os
import sys

import chromadb

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from docs.knowledge_base import KB_ARTICLES
from ml.embeddings import embed

CHROMA_DIR = os.path.join(_PROJECT_ROOT, "chroma_db")
COLLECTION_NAME = "cx_knowledge_base"


def get_chroma_client() -> chromadb.PersistentClient:
    return chromadb.PersistentClient(path=CHROMA_DIR)


def setup_vector_store(force: bool = False) -> chromadb.Collection:
    client = get_chroma_client()

    if force:
        try:
            client.delete_collection(COLLECTION_NAME)
        except Exception:
            pass

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    if collection.count() >= len(KB_ARTICLES):
        print(f"[vector_store] '{COLLECTION_NAME}' already has {collection.count()} docs — skipping.")
        return collection

    texts = [a["title"] + ". " + a["content"] for a in KB_ARTICLES]
    embeddings = embed(texts)

    collection.add(
        ids=[a["id"] for a in KB_ARTICLES],
        embeddings=embeddings,
        documents=[a["content"] for a in KB_ARTICLES],
        metadatas=[{"title": a["title"], "category": a["category"]} for a in KB_ARTICLES],
    )
    print(f"[vector_store] Ingested {len(KB_ARTICLES)} KB articles.")
    return collection


def get_collection() -> chromadb.Collection:
    return setup_vector_store(force=False)


if __name__ == "__main__":
    setup_vector_store(force="--force" in sys.argv)
