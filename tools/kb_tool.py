"""
ChromaDB similarity search over the CX knowledge base.
"""

from __future__ import annotations

import os
import sys

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from ml.embeddings import embed_single
from vector_store.setup import get_collection


def search_kb(query: str, top_k: int = 3) -> list[dict]:
    """
    Embed *query* and return the top-k most relevant KB articles.
    Each result: {id, title, category, content, distance}
    """
    collection = get_collection()
    if collection.count() == 0:
        return []

    query_embedding = embed_single(query)
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    articles = []
    if not results or not results.get("ids"):
        return articles

    for doc_id, content, meta, dist in zip(
        results["ids"][0],
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        articles.append({
            "id": doc_id,
            "title": meta.get("title", ""),
            "category": meta.get("category", ""),
            "content": content,
            "distance": round(float(dist), 4),
        })

    return articles
