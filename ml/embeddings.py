"""
Local embedding helper using sentence-transformers/all-MiniLM-L6-v2.
The model is downloaded once and cached by the sentence-transformers library.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Union

from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def _get_model() -> SentenceTransformer:
    return SentenceTransformer(MODEL_NAME)


def embed(text: Union[str, list[str]]) -> list[list[float]]:
    model = _get_model()
    if isinstance(text, str):
        text = [text]
    embeddings = model.encode(text, convert_to_numpy=True, normalize_embeddings=True)
    return embeddings.tolist()


def embed_single(text: str) -> list[float]:
    return embed(text)[0]
