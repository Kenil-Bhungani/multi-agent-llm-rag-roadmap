"""Corpus ingestion: ZIP extraction, PDF discovery, text extraction and cleaning.

The three framework PDFs form the knowledge base. The Bikeshop roadmap is a
*business input example* and is deliberately NOT indexed (assignment, p.9).
"""
from __future__ import annotations

import hashlib
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from utils.text import clean_text

# Bibliographic metadata taken from the assignment brief (p.7). Matched on file name.
KNOWN_SOURCES = [
    {"match": ("business-transformation", "conceptual-framework"), "key": "wade2015",
     "citation": "Wade (2015)", "title": "Digital business transformation: A conceptual framework",
     "authors": "Wade, M.", "year": 2015, "framework": "Why / What / How to transform (IMD/Cisco)"},
    {"match": ("canvas-marc-peter",), "key": "peter2018",
     "citation": "Peter (2018)", "title": "Digital transformation canvas: The 7 action fields of transformation",
     "authors": "Peter, M. K.", "year": 2018, "framework": "Digital Transformation Canvas - 7 action fields"},
    {"match": ("canvas-a-conceptual",), "key": "elia2024",
     "citation": "Elia et al. (2024)", "title": "The digital transformation canvas: A conceptual framework for leading the digital transformation process",
     "authors": "Elia, G., Solazzo, G., Lerro, A., Pigni, F., & Tucci, C. L.", "year": 2024,
     "framework": "Strategy / Operational pillars / Value / Pitfalls (11 elements)"},
]
BUSINESS_INPUT_HINTS = ("roadmap-template", "bikeshop", "digital-roadmap")


@dataclass
class SourceDocument:
    path: Path
    role: str                    # "knowledge" | "business_input"
    meta: dict
    pages: list[tuple[int, str]] = field(default_factory=list)  # (page_no, cleaned text)


def extract_zip(zip_path: Path, dest: Path) -> list[Path]:
    """Extract a corpus ZIP safely (no path traversal) and return the PDFs found."""
    dest.mkdir(parents=True, exist_ok=True)
    out: list[Path] = []
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            target = (dest / info.filename).resolve()
            if not str(target).startswith(str(dest.resolve())):
                raise ValueError(f"unsafe path in zip: {info.filename}")
            if info.is_dir() or not info.filename.lower().endswith(".pdf"):
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(z.read(info))
            out.append(target)
    return out


def classify(path: Path) -> tuple[str, dict]:
    name = path.name.lower()
    if any(h in name for h in BUSINESS_INPUT_HINTS):
        return "business_input", {"citation": "Peter (2024)", "title": path.stem, "key": "peter2024"}
    for src in KNOWN_SOURCES:
        if all(m in name for m in src["match"]):
            return "knowledge", dict(src)
    return "knowledge", {"key": path.stem[:24], "citation": path.stem, "title": path.stem,
                         "authors": "unknown", "year": None, "framework": "unclassified"}


def read_pdf_text(path: Path) -> list[tuple[int, str]]:
    """Extract text page by page with PyMuPDF; returns [(page_number, cleaned_text)]."""
    import pymupdf  # imported lazily so the module can be imported without PyMuPDF

    pages = []
    with pymupdf.open(path) as doc:
        for i, page in enumerate(doc, start=1):
            txt = clean_text(page.get_text("text"))
            if txt:
                pages.append((i, txt))
    return pages


def load_documents(folder: Path, roles: tuple[str, ...] = ("knowledge",)) -> list[SourceDocument]:
    docs = []
    for pdf in sorted(Path(folder).rglob("*.pdf")):
        role, meta = classify(pdf)
        if role in roles:
            docs.append(SourceDocument(pdf, role, meta, read_pdf_text(pdf)))
    return docs


def corpus_fingerprint(folder: Path) -> str:
    """Hash of file names + sizes + mtimes-independent content hash -> detects corpus changes."""
    h = hashlib.sha256()
    for pdf in sorted(Path(folder).rglob("*.pdf")):
        if classify(pdf)[0] != "knowledge":
            continue
        h.update(pdf.name.encode())
        h.update(hashlib.sha256(pdf.read_bytes()).digest())
    return h.hexdigest()[:16]
