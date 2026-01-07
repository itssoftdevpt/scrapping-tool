from __future__ import annotations

from typing import Iterable
import logging
import re

from bs4 import BeautifulSoup, Tag

from .models import ContentBlock, ExtractedDocument

logger = logging.getLogger(__name__)


NOISE_TAGS = {
    "script",
    "style",
    "nav",
    "footer",
    "header",
    "aside",
    "form",
    "iframe",
    "noscript",
}

NOISE_KEYWORDS = re.compile(
    r"(cookie|banner|subscribe|promo|advert|ads|footer|header|nav|menu|popup)",
    re.IGNORECASE,
)


def extract_document(html: str) -> ExtractedDocument:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup.find_all(NOISE_TAGS):
        tag.decompose()
    for tag in soup.find_all(True):
        attrs = " ".join(
            [str(tag.get("id", "")), " ".join(tag.get("class", []))]
        )
        if attrs and NOISE_KEYWORDS.search(attrs):
            tag.decompose()

    title = soup.title.string.strip() if soup.title and soup.title.string else None
    body = soup.body or soup

    blocks: list[ContentBlock] = []
    for element in body.descendants:
        if isinstance(element, Tag):
            block = _extract_block(element)
            if block:
                blocks.append(block)
    deduped = _dedupe_blocks(blocks)
    return ExtractedDocument(title=title, blocks=deduped)


def _extract_block(tag: Tag) -> ContentBlock | None:
    if tag.name in {"h1", "h2", "h3", "h4", "h5", "h6"}:
        text = tag.get_text(" ", strip=True)
        if text:
            return ContentBlock("heading", text, int(tag.name[1]))
    if tag.name == "p":
        text = tag.get_text(" ", strip=True)
        if text:
            return ContentBlock("paragraph", text)
    if tag.name in {"ul", "ol"}:
        items = [li.get_text(" ", strip=True) for li in tag.find_all("li")]
        items = [item for item in items if item]
        if items:
            return ContentBlock("list", "\n".join(f"- {item}" for item in items))
    if tag.name == "pre":
        text = tag.get_text("\n", strip=True)
        if text:
            return ContentBlock("code", text)
    if tag.name == "table":
        rows = []
        for row in tag.find_all("tr"):
            cells = [cell.get_text(" ", strip=True) for cell in row.find_all(["td", "th"])]
            if any(cells):
                rows.append(" | ".join(cells))
        if rows:
            return ContentBlock("table", "\n".join(rows))
    return None


def _dedupe_blocks(blocks: Iterable[ContentBlock]) -> list[ContentBlock]:
    seen: set[str] = set()
    deduped: list[ContentBlock] = []
    for block in blocks:
        key = f"{block.block_type}:{block.text}"
        if key in seen:
            continue
        seen.add(key)
        deduped.append(block)
    return deduped
