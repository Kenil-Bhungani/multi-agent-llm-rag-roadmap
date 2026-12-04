import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import Paths, Settings  # noqa: E402


@pytest.fixture()
def settings(tmp_path):
    """Isolated settings: real corpus, temp vector db / cache / history; no API keys."""
    root = Path(__file__).resolve().parent.parent
    p = Paths(corpus=root / "data" / "corpus", examples=root / "data" / "examples", vector_db=tmp_path / "vdb",
              cache=tmp_path / "cache", history=tmp_path / "hist", exports=tmp_path / "exp")
    s = Settings(paths=p)
    s.gemini_api_key = s.groq_api_key = ""
    s.embedding_backend = "lexical"       # deterministic and offline for tests
    s.ollama_host = "http://127.0.0.1:9"  # unreachable on purpose
    return s


@pytest.fixture()
def biz():
    from schemas.models import BusinessInput
    return BusinessInput(company_name="Test Bikes", currency="EUR",
                         description="Small family bike shop with 12 employees. Customers complain that repairs are slow and booking is manual. We want a webshop and more online customers.",
                         objectives="Improve customer experience\nGrow online sales", challenges="Manual repair booking\nNo customer data in one place",
                         constraints="Budget up to 120,000 EUR; small team")
