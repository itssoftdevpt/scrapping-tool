from scrape_indexer.chunker import chunk_blocks
from scrape_indexer.models import ContentBlock


def test_chunker_respects_section_path_and_size():
    blocks = [
        ContentBlock("heading", "Title", 1),
        ContentBlock("paragraph", "First paragraph."),
        ContentBlock("heading", "Section", 2),
        ContentBlock("paragraph", "Second paragraph with more text."),
    ]
    chunks = chunk_blocks(blocks, max_chars=30, overlap_chars=5)
    assert chunks[0].section_path == "Title"
    assert chunks[1].section_path == "Title"
    assert "Title > Section" in [chunk.section_path for chunk in chunks]
    assert all(len(chunk.text) <= 30 for chunk in chunks)
