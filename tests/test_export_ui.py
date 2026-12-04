import io

import pandas as pd
import pytest

from services.analysis_service import AnalysisService
from services.export_service import roadmap_csv, roadmap_pdf


@pytest.fixture()
def result(settings, biz):
    svc = AnalysisService(settings, demo=True)
    svc.ensure_index()
    return svc.analyse(biz, "balanced")


def test_csv_export(result):
    df = pd.read_csv(io.BytesIO(roadmap_csv(result.roadmap)))
    assert len(df) == len(result.roadmap.initiatives) and {"Initiative", "Priority", "Phase", "KPIs"} <= set(df.columns)


def test_pdf_export(result):
    pdf = roadmap_pdf(result)
    assert pdf[:4] == b"%PDF" and len(pdf) > 2000


def test_pdf_export_requires_roadmap(result):
    result.roadmap = None
    with pytest.raises(ValueError):
        roadmap_pdf(result)


@pytest.mark.parametrize("page", ["overview", "new_analysis", "rag_explorer", "agent_workspace", "analysis", "roadmap", "responsible_ai", "models", "settings"])
def test_ui_pages_render_without_exception(page):
    from streamlit.testing.v1 import AppTest
    code = f"import sys; sys.path.insert(0,'.')\nfrom ui import theme\ntheme.inject()\nfrom ui.pages import {page}\n{page}.render()"
    at = AppTest.from_string(code, default_timeout=90).run()
    assert not at.exception, at.exception
