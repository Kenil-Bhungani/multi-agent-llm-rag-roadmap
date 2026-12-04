"""Application service layer: the UI talks only to this module (API-ready boundary)."""
from __future__ import annotations

from pathlib import Path

from agents.orchestrator import Orchestrator
from config.settings import get_settings
from llm.model_manager import ModelManager
from rag.ingestion import read_pdf_text
from rag.retriever import Retriever
from schemas.models import AnalysisResult, BusinessInput
from services.history_service import HistoryService
from utils.cache import DiskCache


class AnalysisService:
    def __init__(self, settings=None, demo: bool | None = None):
        self.s = settings or get_settings()
        self.cache = DiskCache(self.s.paths.cache, self.s.cache_enabled)
        self.mm = ModelManager(self.s, self.cache, demo)
        self.retriever = Retriever(self.s, self.cache)
        self.history = HistoryService(self.s.paths.history)
        self.orchestrator = Orchestrator(self.mm, self.retriever)

    def ensure_index(self, force: bool = False) -> str:
        return self.retriever.ensure_index(force)

    def analyse(self, biz: BusinessInput, mode: str = "balanced", progress=None) -> AnalysisResult:
        self.retriever.ensure_index() if not self.retriever.store.chunks else None
        res = self.orchestrator.run(biz, mode, progress)
        self.history.save(res)
        return res

    @staticmethod
    def extract_pdf_text(data: bytes, filename: str = "upload.pdf") -> str:
        """Text of an uploaded company PDF (never written outside a temp file)."""
        import tempfile, os
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            f.write(data); name = f.name
        try:
            return "\n\n".join(t for _, t in read_pdf_text(Path(name)))
        finally:
            os.unlink(name)

    def example_input(self) -> BusinessInput:
        pdfs = sorted(self.s.paths.examples.glob("*.pdf"))
        txt = self.extract_pdf_text(pdfs[0].read_bytes(), pdfs[0].name) if pdfs else ""
        return BusinessInput(company_name="Alexandra's Bikeshop", document_name=pdfs[0].name if pdfs else "", document_text=txt,
                             description="Independent bike shop planning its digital roadmap (business input example from the supplied documents).",
                             objectives="", challenges="", constraints="", currency="GBP")
