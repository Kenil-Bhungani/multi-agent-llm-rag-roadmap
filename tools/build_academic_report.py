"""Builds documentation/Project_Report.pdf from documentation/report_src/report.md,
documentation/responsible_ai.md, documentation/experiments.json and the sample output.
All numbers are read from measured files - nothing is typed in by hand.   Usage: python tools/build_academic_report.py"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (CondPageBreak, Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

DOC = ROOT / "documentation"
FIG = DOC / "report_src"
NAVY, TEAL = "#0B2545", "#13A89E"


# --------------------------------------------------------------- figures
def box(ax, x, y, w, h, text, fc="#EEF3F8", ec=NAVY, fs=8, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.05", fc=fc, ec=ec, lw=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=NAVY, weight="bold" if bold else "normal", wrap=True)


def arrow(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.2))


def fig_architecture(path):
    fig, ax = plt.subplots(figsize=(9, 4.6)); ax.set_xlim(0, 10); ax.set_ylim(0, 5.2); ax.axis("off")
    box(ax, 0.1, 3.9, 1.5, 0.9, "User input\n/ company PDF", "#FFFFFF")
    ag = ["Planner", "Retrieval\n(no LLM)", "Canvas\nAnalysis", "Strategist", "Roadmap\nGenerator", "Evaluator"]
    for i, a in enumerate(ag):
        box(ax, 0.1 + i * 1.62, 2.4, 1.4, 0.9, a, "#DDF3F1" if i != 1 else "#EEF3F8", bold=True)
        if i: arrow(ax, 0.1 + i * 1.62 - 0.22, 2.85, 0.1 + i * 1.62, 2.85)
    arrow(ax, 0.85, 3.9, 0.8, 3.35)
    box(ax, 2.7, 3.9, 2.4, 0.9, "Local RAG: corpus, chunks, embeddings,\npersistent FAISS index", "#FFF7E0")
    arrow(ax, 3.9, 3.9, 3.9, 3.35)
    box(ax, 5.8, 3.9, 2.6, 0.9, "Prompt templates + caches\n(retrieval, agent outputs)", "#FFF7E0")
    box(ax, 0.1, 0.9, 9.5, 0.9, "Multi-LLM router (task, complexity, criticality, availability, latency)\nretry / fallback  ->  Gemini | Groq | Ollama | Demo", "#E5EDFF", fs=8, bold=True)
    for i in range(6): arrow(ax, 0.8 + i * 1.62, 2.4, 0.8 + i * 1.62, 1.85)
    box(ax, 0.1, 0.0, 4.6, 0.6, "Streamlit dashboard (9 pages) via AnalysisService", "#FFFFFF")
    box(ax, 5.0, 0.0, 4.6, 0.6, "Roadmap: history JSON, CSV, PDF", "#FFFFFF")
    fig.savefig(path, dpi=170, bbox_inches="tight"); plt.close(fig)


def fig_gantt(path, rm):
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(rm["initiatives"]) + 1.2))
    cols = {"Short": "#13A89E", "Medium": "#2563EB", "Long": "#7C5CFC"}
    for k, i in enumerate(rm["initiatives"]):
        c = cols[i["phase"].split("-")[0]]
        ax.barh(k, i["duration_months"], left=i["start_month"], color=c)
        ax.text(i["start_month"] + i["duration_months"] + 0.2, k, i["id"], va="center", fontsize=7, color=NAVY)
    ax.set_yticks(range(len(rm["initiatives"]))); ax.set_yticklabels([f"{i['id']} {i['name'][:42]}" for i in rm["initiatives"]], fontsize=7)
    ax.invert_yaxis(); ax.set_xlabel("Month"); ax.grid(axis="x", alpha=.3)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    fig.savefig(path, dpi=170, bbox_inches="tight"); plt.close(fig)


def fig_governance(path):
    fig, ax = plt.subplots(figsize=(9, 3.9)); ax.set_xlim(0, 10); ax.set_ylim(0, 4.4); ax.axis("off")
    base = ["Planner", "Retrieval", "Canvas", "Strategist", "Roadmap\nGenerator", "Evaluator"]
    for i, a in enumerate(base):
        box(ax, 0.1 + i * 1.62, 3.2, 1.4, 0.8, a, "#DDF3F1", bold=True)
    box(ax, 4.6, 1.95, 1.7, 0.8, "Ethics Agent\n(proposed)", "#FDE9D9", fs=8)
    box(ax, 0.1, 1.95, 2.1, 0.8, "PII redaction /\nlocal-only mode (proposed)", "#FDE9D9", fs=8)
    box(ax, 2.4, 1.95, 2.0, 0.8, "Governance / Compliance\nlayer (proposed)", "#FDE9D9", fs=8)
    box(ax, 6.5, 1.95, 1.6, 0.8, "Bias detection\n(proposed)", "#FDE9D9", fs=8)
    box(ax, 8.3, 1.95, 1.5, 0.8, "Explainability\ndashboard", "#FDE9D9", fs=8)
    box(ax, 0.1, 0.8, 3.0, 0.8, "Risk score -> review depth", "#FFF7E0", fs=8)
    box(ax, 3.3, 0.8, 3.2, 0.8, "Human validation workflow", "#FFF7E0", fs=8)
    box(ax, 6.7, 0.8, 3.1, 0.8, "Audit log, monitoring, eco-routing", "#FFF7E0", fs=8)
    box(ax, 0.1, 0.0, 9.7, 0.5, "Pink / yellow = proposed Part 2 extensions (not implemented). Green = implemented agents.", "#FFFFFF", fs=8)
    fig.savefig(path, dpi=170, bbox_inches="tight"); plt.close(fig)


# --------------------------------------------------------------- markdown -> flowables
ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=ss["BodyText"], fontName="Helvetica", fontSize=9.6, leading=13.4, spaceAfter=5, textColor=colors.HexColor("#1B2733"))
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=16, textColor=colors.HexColor(NAVY), spaceBefore=10, spaceAfter=8)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=12, textColor=colors.HexColor("#13607C"), spaceBefore=8, spaceAfter=4)
H3 = ParagraphStyle("h3", parent=ss["Heading3"], fontName="Helvetica-Bold", fontSize=10.5, textColor=colors.HexColor(NAVY), spaceBefore=6, spaceAfter=3)
BUL = ParagraphStyle("bul", parent=BODY, leftIndent=14, bulletIndent=3, spaceAfter=2)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8, leading=10, spaceAfter=0)
CELLH = ParagraphStyle("cellh", parent=CELL, textColor=colors.white, fontName="Helvetica-Bold")


def inline(t: str) -> str:
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"`([^`]+)`", r'<font face="Courier" size="8.5">\1</font>', t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<i>\1</i>", t)
    return t


def md_to_flow(md: str, heading_shift: int = 0):
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip():
            i += 1; continue
        m = re.match(r"^(#{1,4})\s+(.*)", ln)
        if m:
            lvl = len(m.group(1)) + heading_shift
            if lvl == 1:
                out += [CondPageBreak(60 * mm), Paragraph(inline(m.group(2)), H1)]
            else:
                out.append(Paragraph(inline(m.group(2)), H2 if lvl == 2 else H3))
            i += 1; continue
        im = re.match(r"^!\[(.*?)\]\((.*?)\)", ln)
        if im:
            p = FIG / im.group(2)
            if p.exists():
                img = Image(str(p)); r = min(165 * mm / img.drawWidth, 1.0); img.drawWidth *= r; img.drawHeight *= r
                out += [img, Paragraph(f"<i>{inline(im.group(1))}</i>", ParagraphStyle("cap", parent=BODY, fontSize=8, alignment=1))]
            i += 1; continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                if not re.match(r"^\|[\s\-:|]+\|$", lines[i].strip()):
                    rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            ncol = max(len(r) for r in rows)
            rows = [r + [""] * (ncol - len(r)) for r in rows]
            weights = [max(8, min(45, max(len(r[c]) for r in rows))) for c in range(ncol)]
            tot = sum(weights); widths = [170 * mm * w / tot for w in weights]
            data = [[Paragraph(inline(c), CELLH if ri == 0 else CELL) for c in r] for ri, r in enumerate(rows)]
            t = Table(data, colWidths=widths, repeatRows=1)
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY)), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EEF3F8")]),
                                   ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#C5D0DC")), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]))
            out += [t, Spacer(1, 6)]
            continue
        if re.match(r"^(\*|-)\s+", ln):
            while i < len(lines) and re.match(r"^(\*|-)\s+", lines[i]):
                out.append(Paragraph(inline(re.sub(r"^(\*|-)\s+", "", lines[i])), BUL, bulletText="•")); i += 1
            continue
        para = [ln]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||\*\s|-\s|!\[)", lines[i]):
            para.append(lines[i].rstrip()); i += 1
        out.append(Paragraph(inline(" ".join(para)), BODY))
    return out


class Doc(SimpleDocTemplate):
    def afterFlowable(self, fl):
        if isinstance(fl, Paragraph) and fl.style.name == "h1":
            self.notify("TOCEntry", (0, fl.getPlainText(), self.page))


def footer(canvas, doc):
    canvas.saveState(); canvas.setFont("Helvetica", 8); canvas.setFillColor(colors.HexColor("#5B6B7F"))
    canvas.drawString(20 * mm, 10 * mm, "Multi-Agent, Multi-LLM RAG System for Digital Transformation Roadmap Generation")
    canvas.drawRightString(190 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


# --------------------------------------------------------------- build
def main():
    exp = json.loads((DOC / "experiments.json").read_text())
    sample = json.loads((ROOT / "data/examples/sample_output/bikeshop_demo_analysis.json").read_text())
    rm = sample["roadmap"]
    fig_architecture(FIG / "fig_architecture.png"); fig_gantt(FIG / "fig_gantt.png", rm); fig_governance(FIG / "fig_governance.png")
    pt = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True)
    tail = [l for l in pt.stdout.strip().splitlines() if "passed" in l or "failed" in l]
    test_line = tail[-1].strip() if tail else "not run"
    ntests = re.search(r"(\d+) passed", test_line); ntests = int(ntests.group(1)) + (int(re.search(r"(\d+) failed", test_line).group(1)) if "failed" in test_line else 0) if ntests else "n/a"
    ev = sample["evaluation"]
    table = "| ID | Initiative | Priority | Phase | Months | Budget range | Owner |\n|---|---|---|---|---|---|---|\n" + "\n".join(
        f"| {i['id']} | {i['name']} | {i['priority']} | {i['phase'].split(' (')[0]} | {i['start_month']}-{i['start_month'] + i['duration_months']} | "
        f"{i['budget_low']:,.0f} - {i['budget_high']:,.0f} | {i['owner_role']} |" for i in rm["initiatives"])
    p = exp["pipeline"]
    rep = {"CHUNKS": exp["chunks"], "NDOCS": len(exp["documents"]), "EMBEDDER": exp["embedder"], "BUILD_S": exp["index_build_s"], "RELOAD_S": exp["index_reload_s"],
           "BACKEND": exp["vector_backend"], "RETR_MS": f"{min(r['ms'] for r in exp['retrieval'])}-{max(r['ms'] for r in exp['retrieval'])} ms",
           "T_ECO": p["economy"]["seconds"], "T_BAL": p["balanced"]["seconds"], "T_QUA": p["quality"]["seconds"],
           "C_ECO": p["economy"]["model_calls_recorded"], "C_BAL": p["balanced"]["model_calls_recorded"], "C_QUA": p["quality"]["model_calls_recorded"],
           "REPEAT_S": exp["repeat_run_quality"]["seconds"], "CACHED": exp["repeat_run_quality"]["cached_calls"], "REPEAT_CALLS": p["quality"]["model_calls_recorded"],
           "SCORE": ev["overall_score"], "NTESTS": ntests, "TEST_RESULT": test_line, "CURRENCY": rm["currency"], "ROADMAP_TABLE": table,
           "DOC_CHARS": len(sample["input"]["document_text"]),
           "EVAL_SUMMARY": f"score {ev['overall_score']}/100 ({ev['method']}), {len(ev['issues'])} finding(s): " + "; ".join(f"[{i['severity']}] {i['message']}" for i in ev["issues"][:3])}
    md = (FIG / "report.md").read_text(encoding="utf-8")
    rai = (DOC / "responsible_ai.md").read_text(encoding="utf-8")
    secs = {re.match(r"## (\d+)", s).group(1): s for s in re.split(r"\n(?=## )", rai)[1:]}
    def demote(s):  # "## 1. Title" -> "### Title"
        return re.sub(r"^## \d+\.\s*", "### ", s, flags=re.M)
    block = ("# 18. Responsible AI and Ethics\n\nPart 2 is a research and design extension; nothing in chapters 19-21 is implemented in the MVP except where explicitly stated.\n\n" + demote(secs["1"]) + "\n" + demote(secs["2"]) +
             "\n# 19. Governance Strategy\n\n" + demote(secs["4"]) +
             "\n# 20. Proposed Architectural Extensions\n\n![Figure 3 - Proposed Responsible-AI-by-Design architecture (extensions are not implemented)](fig_governance.png)\n\n" + demote(secs["3"]) +
             "\n# 21. Critical Reflection\n\n" + demote(secs["5"]) + "\n" + demote(secs["6"]))
    md = md.replace("{{RAI_SECTIONS}}", block)
    for k, v in rep.items():
        md = md.replace("{{" + k + "}}", str(v))
    left = re.findall(r"\{\{(\w+)\}\}", md)
    assert not left, f"unfilled placeholders: {left}"
    H1c = ParagraphStyle("toch", parent=H1)
    story = [Spacer(1, 45 * mm), Paragraph("Multi-Agent, Multi-LLM RAG System for Digital Transformation Roadmap Generation",
             ParagraphStyle("t", parent=H1, fontSize=24, leading=29, spaceAfter=14)),
             Paragraph("Project report - Part 1 (system) and Part 2 (Responsible AI, Ethics and Governance)", ParagraphStyle("s", parent=BODY, fontSize=13, leading=17)),
             Spacer(1, 18 * mm),
             Paragraph("<b>Subject:</b> Multi-LLM Architectures &amp; Eco-Responsible AI<br/><b>Programme:</b> MSc AI (M2), ECE Paris<br/><b>Professor:</b> Sarah Malaeb<br/><b>Academic year:</b> 2026-2027<br/>"
                       "<b>Group members:</b> ______________________ (complete before submission)<br/><b>Date:</b> " + time.strftime("%d %B %Y"), ParagraphStyle("c", parent=BODY, fontSize=11, leading=18)),
             PageBreak(), Paragraph("Contents", H1c)]
    toc = TableOfContents(); toc.levelStyles = [ParagraphStyle("toc", fontSize=10, leading=15, leftIndent=8)]
    story += [toc, PageBreak()] + md_to_flow(md)
    out = DOC / "Project_Report.pdf"
    doc = Doc(str(out), pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
              title="Multi-Agent, Multi-LLM RAG System for Digital Transformation Roadmap Generation", author="Project group")
    doc.multiBuild(story, onFirstPage=lambda c, d: None, onLaterPages=footer)
    print("report written:", out, out.stat().st_size // 1024, "KB; tests:", test_line)


if __name__ == "__main__":
    main()
