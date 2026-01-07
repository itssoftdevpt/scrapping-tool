from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Iterable

from .config import AppConfig
from .crawler import Crawler
from .embedder import HashEmbedder, SentenceTransformerEmbedder
from .logging_config import setup_logging
from .pipeline import process_page, write_outputs
from .storage import JsonlWriter, SQLiteStorage
from .vector.base import VectorRecord
from .vector.chroma import ChromaVectorStore
from .vector.memory import InMemoryVectorStore

logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape and index web content.")
    parser.add_argument("--config", type=Path, help="Path to YAML config file.")
    parser.add_argument("--env", type=Path, help="Path to .env file.")

    subparsers = parser.add_subparsers(dest="command", required=True)

    crawl_parser = subparsers.add_parser("crawl", help="Crawl and scrape pages.")
    crawl_parser.add_argument("urls", nargs="+", help="Seed URLs to crawl.")

    scrape_parser = subparsers.add_parser("scrape", help="Scrape a single page.")
    scrape_parser.add_argument("url", help="URL to scrape.")

    index_parser = subparsers.add_parser("index", help="Index JSONL chunks into vector DB.")
    index_parser.add_argument("jsonl", type=Path, help="Path to JSONL chunks.")

    search_parser = subparsers.add_parser("search", help="Search vector DB.")
    search_parser.add_argument("query", help="Query text.")
    search_parser.add_argument("--top-k", type=int, default=5)

    args = parser.parse_args()

    config = AppConfig.from_sources(args.config, args.env)
    setup_logging(config.log_level)

    if args.command == "crawl":
        _run_crawl(args.urls, config)
    elif args.command == "scrape":
        _run_crawl([args.url], config, max_depth=0)
    elif args.command == "index":
        _run_index(args.jsonl, config)
    elif args.command == "search":
        _run_search(args.query, config, args.top_k)


def _run_crawl(urls: Iterable[str], config: AppConfig, max_depth: int | None = None) -> None:
    if max_depth is not None:
        config.max_depth = max_depth
    crawler = Crawler(config)
    jsonl_writer = JsonlWriter(config.output_jsonl)
    sqlite_storage = SQLiteStorage(config.output_sqlite) if config.output_sqlite else None

    for result in crawler.crawl(urls):
        processed = process_page(result, config)
        write_outputs(processed, jsonl_writer, sqlite_storage)
        logger.info("Processed %s (%s chunks)", result.url, len(processed.chunks))

    if sqlite_storage:
        sqlite_storage.close()


def _run_index(jsonl_path: Path, config: AppConfig) -> None:
    embedder = _build_embedder(config)
    store = _build_vector_store(config)

    texts: list[str] = []
    records: list[VectorRecord] = []
    with jsonl_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            payload = json.loads(line)
            texts.append(payload["text"])
            metadata = {k: v for k, v in payload.items() if k != "text"}
            records.append(
                VectorRecord(
                    id=payload["hash_id"],
                    embedding=[],
                    metadata=metadata,
                    document=payload["text"],
                )
            )
            if len(texts) >= 32:
                _flush_embeddings(embedder, store, texts, records)
                texts, records = [], []

    if texts:
        _flush_embeddings(embedder, store, texts, records)


def _run_search(query: str, config: AppConfig, top_k: int) -> None:
    embedder = _build_embedder(config)
    store = _build_vector_store(config)
    embedding = embedder.embed([query])[0]
    results = store.query(embedding, top_k)
    print(json.dumps(results, indent=2, ensure_ascii=False))


def _flush_embeddings(
    embedder,
    store,
    texts: list[str],
    records: list[VectorRecord],
) -> None:
    embeddings = embedder.embed(texts)
    for record, embedding in zip(records, embeddings):
        record.embedding = embedding
    store.add(records)


def _build_embedder(config: AppConfig):
    if config.embedding_backend == "sentence-transformers":
        return SentenceTransformerEmbedder(config.embedding_model)
    if config.embedding_backend == "hash":
        return HashEmbedder()
    raise ValueError(f"Unsupported embedding backend: {config.embedding_backend}")


def _build_vector_store(config: AppConfig):
    if config.vector_backend == "chroma":
        return ChromaVectorStore(config.vector_collection, persist_path=".vector")
    if config.vector_backend == "memory":
        return InMemoryVectorStore()
    raise ValueError(f"Unsupported vector backend: {config.vector_backend}")
