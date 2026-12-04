"""Paragraph-aware chunking with overlap; keeps source + page metadata on every chunk."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from rag.ingestion import SourceDocument


@dataclass
class Chunk:
    id: str
    text: str
    source_key: str
    citation: str
    title: str
    framework: str
    file: str
    page: int

    def to_dict(self) -> dict:
        return asdict(self)


def split_text(text: str, size: int, overlap: int) -> list[str]:
    """Greedy paragraph packing; very long paragraphs are cut on sentence boundaries."""
    units: list[str] = []
    for para in re.split(r"\n\s*\n", text):
        para = re.sub(r"\s+", " ", para).strip()
        if not para:
            continue
        if len(para) <= size:
            units.append(para)
        else:
            units.extend(s.strip() for s in re.split(r"(?<=[.!?])\s+", para) if s.strip())
    chunks, cur = [], ""
    for u in units:
        if cur and len(cur) + len(u) + 1 > size:
            chunks.append(cur)
            tail = cur[-overlap:] if overlap else ""
            cur = (tail[tail.find(" ") + 1:] + " " + u).strip() if tail else u
        else:
            cur = f"{cur} {u}".strip()
    if cur:
        chunks.append(cur)
    return [c for c in chunks if len(c) > 40]  # drop fragments such as page numbers


def chunk_documents(docs: list[SourceDocument], size: int = 900, overlap: int = 150) -> list[Chunk]:
    out: list[Chunk] = []
    for d in docs:
        for page_no, text in d.pages:
            for j, piece in enumerate(split_text(text, size, overlap)):
                out.append(Chunk(
                    id=f"{d.meta['key']}-p{page_no}-{j}", text=piece, source_key=d.meta["key"],
                    citation=d.meta.get("citation", ""), title=d.meta.get("title", ""),
                    framework=d.meta.get("framework", ""), file=d.path.name, page=page_no))
    return out
