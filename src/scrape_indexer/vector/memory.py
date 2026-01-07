from __future__ import annotations

from typing import Iterable
import math

from .base import VectorRecord, VectorStore


class InMemoryVectorStore(VectorStore):
    def __init__(self) -> None:
        self._records: list[VectorRecord] = []

    def add(self, records: Iterable[VectorRecord]) -> None:
        self._records.extend(list(records))

    def query(self, query_embedding: list[float], top_k: int) -> list[dict[str, object]]:
        scored = [
            (record, _cosine_similarity(query_embedding, record.embedding))
            for record in self._records
        ]
        scored.sort(key=lambda item: item[1], reverse=True)
        results = []
        for record, score in scored[:top_k]:
            results.append(
                {
                    "id": record.id,
                    "distance": 1 - score,
                    "document": record.document,
                    "metadata": record.metadata,
                }
            )
        return results


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    numerator = sum(a * b for a, b in zip(left, right))
    denom_left = math.sqrt(sum(a * a for a in left))
    denom_right = math.sqrt(sum(b * b for b in right))
    denom = denom_left * denom_right
    if denom == 0:
        return 0.0
    return numerator / denom
