from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable
import logging

from .chunker import Chunk, chunk_blocks
from .config import AppConfig
from .crawler import CrawlResult
from .extractor import extract_document
from .metadata import ChunkMetadata, build_metadata
from .storage import JsonlWriter, SQLiteStorage

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class ProcessedPage:
    chunks: list[Chunk]
    metadata: list[ChunkMetadata]


def process_page(result: CrawlResult, config: AppConfig) -> ProcessedPage:
    document = extract_document(result.html)
    chunks = chunk_blocks(
        document.blocks,
        max_chars=config.chunk_max_chars,
        overlap_chars=config.chunk_overlap_chars,
    )
    metadata = [
        build_metadata(chunk, result.url, document.title, result.fetched_at)
        for chunk in chunks
    ]
    return ProcessedPage(chunks=chunks, metadata=metadata)


def write_outputs(
    processed: ProcessedPage,
    jsonl_writer: JsonlWriter,
    sqlite_storage: SQLiteStorage | None,
) -> None:
    jsonl_writer.write(processed.chunks, processed.metadata)
    if sqlite_storage:
        sqlite_storage.write(processed.chunks, processed.metadata)
