from datetime import datetime, timezone

from scrape_indexer.chunker import Chunk
from scrape_indexer.metadata import build_metadata
from scrape_indexer.storage import JsonlWriter, SQLiteStorage


def test_jsonl_and_sqlite_storage(tmp_path):
    chunk = Chunk(text="Hello world", block_type="paragraph", section_path="Intro", chunk_index=0)
    metadata = build_metadata(chunk, "https://example.com", "Example", datetime.now(timezone.utc))

    jsonl_path = tmp_path / "chunks.jsonl"
    json_writer = JsonlWriter(jsonl_path)
    json_writer.write([chunk], [metadata])
    assert jsonl_path.read_text().strip()

    sqlite_path = tmp_path / "chunks.db"
    storage = SQLiteStorage(sqlite_path)
    storage.write([chunk], [metadata])
    storage.close()
    assert sqlite_path.exists()
