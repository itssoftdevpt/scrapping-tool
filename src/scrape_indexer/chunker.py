from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .models import ContentBlock


@dataclass(slots=True)
class Chunk:
    text: str
    block_type: str
    section_path: str
    chunk_index: int


def chunk_blocks(
    blocks: Iterable[ContentBlock],
    max_chars: int,
    overlap_chars: int,
) -> list[Chunk]:
    chunks: list[Chunk] = []
    section_stack: list[str] = []
    buffer: list[str] = []
    buffer_type = "paragraph"
    index = 0

    def flush() -> None:
        nonlocal buffer, index
        if not buffer:
            return
        text = "\n".join(buffer).strip()
        if not text:
            buffer = []
            return
        chunk_texts = _split_with_overlap(text, max_chars, overlap_chars)
        for piece in chunk_texts:
            chunks.append(
                Chunk(
                    text=piece,
                    block_type=buffer_type,
                    section_path=" > ".join(section_stack),
                    chunk_index=index,
                )
            )
            index += 1
        buffer = []

    for block in blocks:
        if block.block_type == "heading":
            flush()
            section_stack = _update_section_stack(section_stack, block)
            buffer_type = "heading"
            buffer = [block.text]
            flush()
            buffer_type = "paragraph"
            continue
        if not buffer:
            buffer_type = block.block_type
        buffer.append(block.text)
        if sum(len(part) for part in buffer) >= max_chars:
            flush()

    flush()
    return chunks


def _update_section_stack(stack: list[str], block: ContentBlock) -> list[str]:
    level = block.heading_level or 1
    new_stack = stack[: level - 1]
    new_stack.append(block.text)
    return new_stack


def _split_with_overlap(text: str, max_chars: int, overlap: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + max_chars)
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = max(0, end - overlap)
    return chunks
