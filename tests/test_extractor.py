import importlib.util

import pytest

if importlib.util.find_spec("bs4") is None:
    pytest.skip("bs4 not installed", allow_module_level=True)

from scrape_indexer.extractor import extract_document


def test_extract_document_removes_noise_and_extracts_blocks():
    html = """
    <html>
      <head><title>Test Page</title></head>
      <body>
        <nav>Navigation</nav>
        <h1>Main Heading</h1>
        <p>This is a paragraph.</p>
        <script>console.log('noise');</script>
      </body>
    </html>
    """
    doc = extract_document(html)
    assert doc.title == "Test Page"
    texts = [block.text for block in doc.blocks]
    assert "Main Heading" in texts
    assert "This is a paragraph." in texts
    assert "Navigation" not in texts
