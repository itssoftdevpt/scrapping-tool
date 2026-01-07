from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Iterable, Optional
import json
import sqlite3

from .chunker import Chunk
from .metadata import ChunkMetadata


class JsonlWriter:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, chunks: Iterable[Chunk], metadata: Iterable[ChunkMetadata]) -> None:
        with self._path.open("a", encoding="utf-8") as handle:
            for chunk, meta in zip(chunks, metadata):
                payload = {
                    "text": chunk.text,
                    "block_type": chunk.block_type,
                    "section_path": chunk.section_path,
                    "chunk_index": chunk.chunk_index,
                    **asdict(meta),
                }
                handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


class SQLiteStorage:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(self._path)
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        cursor = self._connection.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT,
                hash_id TEXT,
                chunk_index INTEGER,
                chunk_type TEXT,
                section_path TEXT,
                title TEXT,
                language TEXT,
                keywords TEXT,
                timestamp TEXT,
                text TEXT
            )
            """
        )
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_chunks_url ON chunks(url)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_chunks_hash ON chunks(hash_id)")
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_chunks_timestamp ON chunks(timestamp)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_chunks_section ON chunks(section_path)"
        )
        self._connection.commit()

    def write(self, chunks: Iterable[Chunk], metadata: Iterable[ChunkMetadata]) -> None:
        cursor = self._connection.cursor()
        for chunk, meta in zip(chunks, metadata):
            cursor.execute(
                """
                INSERT INTO chunks (
                    url, hash_id, chunk_index, chunk_type, section_path,
                    title, language, keywords, timestamp, text
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    meta.source_url,
                    meta.hash_id,
                    meta.chunk_index,
                    meta.chunk_type,
                    meta.section_path,
                    meta.title,
                    meta.language,
                    json.dumps(meta.keywords, ensure_ascii=False),
                    meta.timestamp,
                    chunk.text,
                ),
            )
        self._connection.commit()

    def close(self) -> None:
        self._connection.close()
