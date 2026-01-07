from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import hashlib
import importlib.util
import json
import re
from collections import Counter

from .chunker import Chunk


STOPWORDS = {
    "the",
    "and",
    "a",
    "an",
    "to",
    "of",
    "in",
    "on",
    "for",
    "with",
    "is",
    "are",
    "was",
    "were",
    "be",
    "by",
    "as",
    "or",
    "that",
    "this",
    "it",
    "from",
    "at",
    "not",
}


@dataclass(slots=True)
class ChunkMetadata:
    source_url: str
    chunk_index: int
    chunk_type: str
    section_path: str
    keywords: list[str]
    hash_id: str
    timestamp: str
    title: str | None
    language: str

    def to_json(self) -> str:
        return json.dumps(
            {
                "source_url": self.source_url,
                "chunk_index": self.chunk_index,
                "chunk_type": self.chunk_type,
                "section_path": self.section_path,
                "keywords": self.keywords,
                "hash_id": self.hash_id,
                "timestamp": self.timestamp,
                "title": self.title,
                "language": self.language,
            },
            ensure_ascii=False,
        )


WORD_RE = re.compile(r"[\w']+")


def build_metadata(
    chunk: Chunk,
    source_url: str,
    title: str | None,
    timestamp: datetime,
) -> ChunkMetadata:
    keywords = extract_keywords(chunk.text)
    hash_id = stable_hash(source_url, chunk.text)
    language = detect_language(chunk.text)
    return ChunkMetadata(
        source_url=source_url,
        chunk_index=chunk.chunk_index,
        chunk_type=chunk.block_type,
        section_path=chunk.section_path,
        keywords=keywords,
        hash_id=hash_id,
        timestamp=timestamp.isoformat(),
        title=title,
        language=language,
    )


def extract_keywords(text: str, max_keywords: int = 8) -> list[str]:
    words = [word.lower() for word in WORD_RE.findall(text)]
    filtered = [word for word in words if word not in STOPWORDS and len(word) > 2]
    if not filtered:
        return []
    counts = Counter(filtered)
    return [word for word, _ in counts.most_common(max_keywords)]


def stable_hash(url: str, text: str) -> str:
    digest = hashlib.sha256(f"{url}|{text}".encode("utf-8")).hexdigest()
    return digest


def detect_language(text: str) -> str:
    spec = importlib.util.find_spec("langdetect")
    if spec is None:
        return "unknown"
    from langdetect import detect

    return detect(text)
