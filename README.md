# Scrape Indexer

A production-ready Python web scraping and indexing system that crawls responsibly, extracts clean content, chunks it for LLM usage, and stores it in retrieval-friendly formats.

## Features

- **Robots-aware crawling** with rate limiting, retries, and domain throttling.
- **Clean content extraction** with noise removal and structure preservation.
- **Semantic chunking** based on heading hierarchy and paragraph boundaries.
- **Rich metadata** for every chunk (keywords, section path, language, hash IDs, timestamps).
- **Streaming pipeline** for memory efficiency.
- **Storage** to JSONL and optional SQLite with indexes.
- **Vector DB integration** (default: ChromaDB) with pluggable backends.
- **CLI interface** for crawl, scrape, index, and search.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Optional dependencies:

```bash
pip install chromadb sentence-transformers langdetect
```

## Configuration

Create a `.env` or YAML config file. Example `.env`:

```env
USER_AGENT=ScrapeIndexerBot/1.0
RESPECT_ROBOTS=true
MAX_DEPTH=2
CONCURRENCY=4
PER_DOMAIN_DELAY=1.0
MAX_RETRIES=3
BACKOFF_FACTOR=0.5
TIMEOUT_SECONDS=15.0
OUTPUT_JSONL=output/chunks.jsonl
OUTPUT_SQLITE=output/chunks.db
CHUNK_MAX_CHARS=2000
CHUNK_OVERLAP_CHARS=200
VECTOR_BACKEND=chroma
VECTOR_COLLECTION=scraped_chunks
EMBEDDING_BACKEND=sentence-transformers
EMBEDDING_MODEL=all-MiniLM-L6-v2
LOG_LEVEL=INFO
```

Example YAML (`config.yaml`):

```yaml
user_agent: ScrapeIndexerBot/1.0
respect_robots: true
max_depth: 2
concurrency: 4
per_domain_delay: 1.0
max_retries: 3
backoff_factor: 0.5
timeout_seconds: 15.0
output_jsonl: output/chunks.jsonl
output_sqlite: output/chunks.db
chunk_max_chars: 2000
chunk_overlap_chars: 200
vector_backend: chroma
vector_collection: scraped_chunks
embedding_backend: sentence-transformers
embedding_model: all-MiniLM-L6-v2
log_level: INFO
```

## Usage

### Crawl

```bash
scrape-indexer --config config.yaml crawl https://example.com
```

### Scrape a single page

```bash
scrape-indexer scrape https://example.com
```

### Index JSONL into vector DB

```bash
scrape-indexer index output/chunks.jsonl
```

### Search

```bash
scrape-indexer search "pricing and plans" --top-k 5
```

## Output

- **JSONL**: `output/chunks.jsonl` contains one chunk per line with metadata.
- **SQLite**: `output/chunks.db` contains a `chunks` table with indexes on URL, hash ID, timestamp, and section path.
- **Vector DB**: ChromaDB stores embeddings and metadata for similarity search.

## Development

```bash
pip install -r requirements.txt
pytest
```
