"""Local embeddings (ADR 0006): independent of the chat provider, fixed 384 dimensions."""

from __future__ import annotations

import hashlib
import math
import os
from functools import lru_cache
from typing import Protocol

EMBEDDING_DIM = 384


class Embedder(Protocol):
    model_name: str

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class FastEmbedder:
    def __init__(self, model_name: str):
        from fastembed import TextEmbedding  # heavy import, only when actually embedding

        self.model_name = model_name
        # Docker images pre-download the model into FASTEMBED_CACHE_PATH so startup needs no network.
        self._model = TextEmbedding(model_name=model_name, cache_dir=os.environ.get("FASTEMBED_CACHE_PATH"))

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [vec.tolist() for vec in self._model.embed(texts)]


class HashEmbedder:
    """Deterministic, dependency-free embedder for tests (bag of hashed tokens, L2-normalized)."""

    model_name = "hash-test"

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            vec = [0.0] * EMBEDDING_DIM
            for token in t.lower().split():
                h = int(hashlib.md5(token.encode()).hexdigest(), 16)
                vec[h % EMBEDDING_DIM] += 1.0
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            out.append([v / norm for v in vec])
        return out


@lru_cache
def get_embedder(model_name: str) -> Embedder:
    return FastEmbedder(model_name)


def to_pgvector(vec: list[float]) -> str:
    return "[" + ",".join(f"{v:.6f}" for v in vec) + "]"
