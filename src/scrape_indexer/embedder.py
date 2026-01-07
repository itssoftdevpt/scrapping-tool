from __future__ import annotations

import importlib.util

from .vector.base import Embedder


class SentenceTransformerEmbedder(Embedder):
    def __init__(self, model_name: str) -> None:
        spec = importlib.util.find_spec("sentence_transformers")
        if spec is None:
            raise RuntimeError(
                "sentence-transformers is not installed. Install with `pip install sentence-transformers`."
            )
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)

    def embed(self, texts: list[str]) -> list[list[float]]:
        embeddings = self._model.encode(texts, normalize_embeddings=True)
        return [embedding.tolist() for embedding in embeddings]


class HashEmbedder(Embedder):
    def __init__(self, dimensions: int = 64) -> None:
        self._dimensions = dimensions

    def embed(self, texts: list[str]) -> list[list[float]]:
        results: list[list[float]] = []
        for text in texts:
            vector = [0.0] * self._dimensions
            for idx, char in enumerate(text.encode("utf-8")):
                vector[idx % self._dimensions] += float(char)
            norm = sum(value * value for value in vector) ** 0.5
            if norm:
                vector = [value / norm for value in vector]
            results.append(vector)
        return results
