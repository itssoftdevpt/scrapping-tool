from __future__ import annotations

import importlib.util

from .base import VectorRecord, VectorStore


class ChromaVectorStore(VectorStore):
    def __init__(self, collection_name: str, persist_path: str | None = None) -> None:
        spec = importlib.util.find_spec("chromadb")
        if spec is None:
            raise RuntimeError("chromadb is not installed. Install with `pip install chromadb`.")
        import chromadb

        settings = chromadb.config.Settings(
            persist_directory=persist_path,
        )
        self._client = chromadb.Client(settings)
        self._collection = self._client.get_or_create_collection(collection_name)

    def add(self, records):
        ids = [record.id for record in records]
        documents = [record.document for record in records]
        embeddings = [record.embedding for record in records]
        metadatas = [record.metadata for record in records]
        if ids:
            self._collection.add(
                ids=ids, documents=documents, embeddings=embeddings, metadatas=metadatas
            )

    def query(self, query_embedding, top_k: int):
        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
        )
        payloads = []
        for idx in range(len(results["ids"][0])):
            payloads.append(
                {
                    "id": results["ids"][0][idx],
                    "distance": results["distances"][0][idx],
                    "document": results["documents"][0][idx],
                    "metadata": results["metadatas"][0][idx],
                }
            )
        return payloads
