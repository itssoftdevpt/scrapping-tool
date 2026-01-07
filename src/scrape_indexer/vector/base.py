from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Protocol


@dataclass(slots=True)
class VectorRecord:
    id: str
    embedding: list[float]
    metadata: dict[str, object]
    document: str


class VectorStore(Protocol):
    def add(self, records: Iterable[VectorRecord]) -> None:
        ...

    def query(self, query_embedding: list[float], top_k: int) -> list[dict[str, object]]:
        ...


class Embedder(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]:
        ...
