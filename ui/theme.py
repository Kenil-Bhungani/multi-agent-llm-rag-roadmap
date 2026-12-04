"""Visual theme + small HTML helpers (cards, badges, headers)."""
from __future__ import annotations

import html

import streamlit as st

NAVY, TEAL, BLUE, SLATE = "#0B2545", "#13A89E", "#2563EB", "#5B6B7F"
PRIORITY_COLOURS = {"High": "#D64550", "Medium": "#E0A100", "Low": "#5B8DEF"}
PHASE_COLOURS = ["#13A89E", "#2563EB", "#7C5CFC"]

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea {{ font-family: 'Inter', 'Segoe UI', system-ui, sans-serif !important; }}
.stApp {{ background: #F6F8FB; }}
.block-container {{ padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1280px; }}
section[data-testid="stSidebar"] {{ background: {NAVY}; }}
section[data-testid="stSidebar"] * {{ color: #DCE6F2 !important; }}
section[data-testid="stSidebar"] [data-testid="stSidebarNav"] a[aria-current="page"] {{ background: rgba(255,255,255,.12); border-radius: 8px; }}
h1, h2, h3 {{ color: {NAVY}; letter-spacing: -0.01em; }}
.page-head {{ margin-bottom: 1.2rem; }}
.page-head h1 {{ font-size: 1.65rem; font-weight: 700; margin: 0; }}
.page-head p {{ color: {SLATE}; margin: .25rem 0 0 0; font-size: .95rem; }}
.card {{ background: #fff; border: 1px solid #E3E9F0; border-radius: 12px; padding: 1rem 1.15rem; box-shadow: 0 1px 2px rgba(11,37,69,.04); height: 100%; }}
.card h4 {{ margin: 0 0 .35rem 0; font-size: .95rem; color: {NAVY}; }}
.card .sub {{ color: {SLATE}; font-size: .82rem; }}
.kpi {{ background:#fff; border:1px solid #E3E9F0; border-radius:12px; padding:.9rem 1.1rem; }}
.kpi .v {{ font-size: 1.6rem; font-weight: 700; color: {NAVY}; line-height: 1.1; }}
.kpi .l {{ font-size: .78rem; color: {SLATE}; text-transform: uppercase; letter-spacing: .05em; margin-top: .25rem; }}
.badge {{ display:inline-block; padding: .12rem .55rem; border-radius: 999px; font-size: .72rem; font-weight: 600; margin-right:.3rem; }}
.b-ok {{ background:#E3F6F4; color:#0B7A72; }} .b-warn {{ background:#FFF3D6; color:#8A6100; }}
.b-bad {{ background:#FDE4E6; color:#A1262F; }} .b-info {{ background:#E5EDFF; color:#1B47B8; }} .b-mute {{ background:#EDF0F4; color:#4C5B6C; }}
.demo-banner {{ background:#FFF3D6; border:1px solid #F0D08A; color:#6B4B00; padding:.55rem .9rem; border-radius:10px; font-size:.88rem; margin-bottom: 1rem; }}
.passage {{ border-left: 3px solid {TEAL}; background:#fff; padding:.6rem .9rem; border-radius: 0 8px 8px 0; margin-bottom:.6rem; font-size:.88rem; }}
.passage .src {{ font-size:.75rem; color:{SLATE}; margin-bottom:.2rem; }}
div[data-testid="stMetric"] {{ background:#fff; border:1px solid #E3E9F0; padding:.7rem 1rem; border-radius:12px; }}
.stButton > button[kind="primary"] {{ background:{BLUE}; border:0; border-radius:8px; font-weight:600; }}
</style>
"""

STATUS_BADGE = {"done": "b-ok", "ok": "b-ok", "running": "b-info", "pending": "b-mute", "skipped": "b-mute", "degraded": "b-warn",
                "failed": "b-bad", "cached": "b-info", "fallback": "b-warn", "demo": "b-warn", "none": "b-mute"}


def inject():
    st.markdown(CSS, unsafe_allow_html=True)


def esc(x) -> str:
    return html.escape(str(x))


def header(title: str, sub: str = ""):
    st.markdown(f'<div class="page-head"><h1>{esc(title)}</h1><p>{esc(sub)}</p></div>', unsafe_allow_html=True)


def badge(text: str, kind: str | None = None) -> str:
    return f'<span class="badge {kind or STATUS_BADGE.get(str(text).lower(), "b-mute")}">{esc(text)}</span>'


def kpi(col, value, label):
    col.markdown(f'<div class="kpi"><div class="v">{esc(value)}</div><div class="l">{esc(label)}</div></div>', unsafe_allow_html=True)


def card(title: str, body_html: str, sub: str = ""):
    st.markdown(f'<div class="card"><h4>{esc(title)}</h4>{"<div class=sub>" + esc(sub) + "</div>" if sub else ""}{body_html}</div>', unsafe_allow_html=True)


def demo_banner(result=None):
    if result is None or getattr(result, "demo", False):
        st.markdown('<div class="demo-banner"><b>Demo mode.</b> Outputs are produced by deterministic rules, not by a language model, '
                    'and must not be presented as LLM results. Add an API key (Model Management) for live analyses.</div>', unsafe_allow_html=True)


def empty_state(msg: str, hint: str = ""):
    st.info(f"{msg}  {hint}")


def plotly_layout(fig, height=380):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Inter, Segoe UI, sans-serif", color=NAVY))
    return fig
