from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class ContentBlock:
    block_type: str
    text: str
    heading_level: int | None = None


@dataclass(slots=True)
class ExtractedDocument:
    title: str | None
    blocks: list[ContentBlock]
