"""Deterministic, rule-based logic.

Used for (a) DEMO mode payloads, (b) graceful degradation when every LLM fails, and
(c) the Evaluator's real consistency checks. Output produced from (a)/(b) is always
labelled as rule-based - it is never presented as an LLM result.
"""
from __future__ import annotations

import re

from schemas.models import (CANVAS_FIELDS, PHASES, BusinessInput, CanvasAnalysis, CaseAnalysis, Evaluation, Initiative,
                            Issue, Roadmap, Strategy, parse_amount)

FIELD_KEYWORDS = {
    "Customer Centricity": ["customer", "client", "satisfaction", "nps", "loyal", "experience", "segment", "feedback", "personalis", "personaliz", "service quality"],
    "New Technologies": ["software", "app ", "iot", "automation", "ai ", "artificial", "technolog", "digital tool", "erp", "crm", "platform", "robot"],
    "Cloud and Data": ["cloud", "data", "analytics", "database", "crm", "erp", "infrastructure", "dashboard", "reporting", "spreadsheet", "excel", "report"],
    "Digital Business Development": ["new service", "subscription", "business model", "launch", "expan", "second", "partnership", "e-commerce", "online shop", "new market", "new product", "diversif"],
    "Process Engineering": ["process", "manual", "automat", "workflow", "order", "repair", "efficien", "inventory", "paper", "slow", "delay", "invoice", "cost"],
    "Digital Leadership and Culture": ["employee", "staff", "team", "culture", "training", "skills", "leadership", "change", "work strategy", "satisfaction"],
    "Digital Marketing": ["marketing", "social media", "campaign", "video", "seo", "website", "online", "community", "follower", "advertis", "brand"],
}
GUIDE = {  # short field descriptions paraphrasing the Digital Transformation Canvas guiding questions (Peter, 2018)
    "Customer Centricity": "target segments, satisfaction per segment, digital customer needs, personalised offers",
    "New Technologies": "relevant platforms/apps/IoT and which technologies fit the business",
    "Cloud and Data": "data-driven decisions, available vs missing data, flexible web-based IT infrastructure",
    "Digital Business Development": "new or extended services, business models, platforms and cooperations",
    "Process Engineering": "automation and optimisation of core processes",
    "Digital Leadership and Culture": "management principles, skills, culture and change management",
    "Digital Marketing": "digital sales, communication, customer service and relationship management",
}
PROBLEM_KW = ["problem", "challenge", "slow", "manual", "lack", "loss", "declin", "compet", "cost", "delay", "difficult", "struggl", "risk", "limited", "no ", "not ", "inefficien", "complain", "churn", "error"]
OPP_KW = ["expand", "grow", "new ", "launch", "opportunit", "subscription", "online", "increase", "improve", "build", "develop", "implement"]
DRIVERS = {
    "Customer pressure / changing expectations": ["customer", "client", "expect", "experience", "satisf"],
    "Competition / industry disruption": ["compet", "rival", "market share", "disrupt", "new entrant"],
    "Emerging technologies": ["technolog", "software", "automation", "ai ", "digital tool", "platform"],
    "Market evolution / growth": ["expand", "grow", "market", "second", "new region", "launch"],
    "Performance, cost and agility": ["cost", "efficien", "manual", "slow", "process", "productiv", "agil"],
}


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [re.sub(r"\s+", " ", p).strip(" -•*\t") for p in parts if len(p.strip()) > 15]


def match_sentences(text: str, kws: list[str], limit: int = 3) -> list[str]:
    out, seen = [], set()
    for s in sentences(text):
        low = " " + s.lower()
        if len(s.split()) >= 5 and s.lower() not in seen and any(k in low for k in kws):
            seen.add(s.lower())
            out.append(s[:220])
        if len(out) >= limit:
            break
    return out


def detect_budget_cap(text: str) -> float | None:
    """Explicit budget limit such as 'Budget up to £150,000' or 'budget 120,000 EUR' (currency symbol or code required)."""
    pat = r"(?:budget|cap|limit|maximum|max\.?|up to|no more than|within)\D{0,40}?([£€$])?\s?(\d[\d,\.]*)\s*([kKmM])?\s*(EUR|GBP|USD|CHF|INR|euros?|pounds?|dollars?)?"
    for m in re.finditer(pat, text, re.I):
        if not (m.group(1) or m.group(4)):
            continue
        v = parse_amount(m.group(2) + (m.group(3) or ""))
        if v and v >= 1000:
            return v
    return None


def company_scale(text: str) -> tuple[str, float]:
    low = text.lower()
    m = re.search(r"(\d[\d,]*)\s*(?:employees|staff members|people)", low)
    n = int(m.group(1).replace(",", "")) if m else None
    if n is not None:
        return (f"{n} employees", 1.0 if n < 50 else 2.0 if n < 250 else 5.0)
    if any(w in low for w in ("sme", "small", "shop", "family", "start-up", "startup", "bikeshop")):
        return ("small / medium enterprise (inferred)", 1.0)
    if any(w in low for w in ("multinational", "large company", "corporation", "listed company")):
        return ("large organisation (inferred)", 5.0)
    return ("not stated", 1.0)


# ============================== PLANNER ==================================
def plan_heuristic(biz: BusinessInput) -> dict:
    text = biz.full_text()
    size, _ = company_scale(text)
    low = text.lower()
    industry = next((n for n, kws in {"retail / bicycles": ["bike", "bicycle", "cycling"], "retail": ["shop", "store", "retail"],
                     "manufacturing": ["factory", "manufactur", "production"], "financial services": ["bank", "insurance", "finance"],
                     "healthcare": ["hospital", "patient", "clinic", "health"], "logistics": ["logistic", "transport", "delivery"],
                     "hospitality": ["hotel", "restaurant", "tourism"]}.items() if any(k in low for k in kws)), "not stated")
    drivers = []
    for name, kws in DRIVERS.items():
        ev = match_sentences(text, kws, 1)
        if ev:
            drivers.append({"driver": name, "evidence": ev[0]})
    objectives = [o.strip(" -•*") for o in re.split(r"\n|;", biz.objectives) if o.strip()] or match_sentences(text, ["goal", "aim", "objective", "want", "wish", "priorit", "focus"], 4)
    constraints = [c.strip(" -•*") for c in re.split(r"\n|;", biz.constraints) if c.strip()]
    problems = [p.strip(" -•*") for p in re.split(r"\n|;", biz.challenges) if p.strip()] or match_sentences(text, PROBLEM_KW, 4)
    missing = []
    checks = {"budget limit": ["budget", "£", "€", "$"], "time horizon / deadlines": ["month", "year", "deadline", "by "],
              "current IT systems": ["erp", "crm", "software", "system", "excel"], "team size / digital skills": ["employee", "staff", "team", "skills"],
              "customer data and segments": ["customer data", "segment", "database", "crm"], "baseline KPIs": ["nps", "%", "revenue", "sales", "satisfaction"]}
    for label, kws in checks.items():
        if not any(k in low for k in kws):
            missing.append(label + " not stated")
    what = [f for f, kws in FIELD_KEYWORDS.items() if match_sentences(text, kws, 1)]
    return {
        "company_summary": (biz.description.strip() or sentences(text)[0] if sentences(text) else biz.company_name)[:400],
        "industry": industry, "size": size, "business_model": "not stated (rule-based extraction)",
        "problems": problems[:5], "opportunities": match_sentences(text, OPP_KW, 4), "objectives": objectives[:5],
        "constraints": constraints[:5], "budget_cap": detect_budget_cap(biz.constraints + " " + biz.description),
        "why_drivers": drivers[:4],
        "strategic_purpose": ("Seize the stated growth opportunities and address the stated problems through targeted digital initiatives."
                              if objectives or problems else "Not enough information to state a purpose."),
        "what_candidates": what, "how_considerations": ["Start with quick wins and data foundations", "Phase initiatives by dependency and capacity",
                                                      "Assign clear owners and measurable KPIs"],
        "missing_information": missing}


# ============================== CANVAS ===================================
def canvas_heuristic(case: CaseAnalysis, biz: BusinessInput, sources: dict[str, str]) -> dict:
    text = biz.full_text()
    out = []
    for f in CANVAS_FIELDS:
        kws = FIELD_KEYWORDS[f]
        ev = match_sentences(text, kws, 3)
        n = len(ev)
        problems = [p for p in case.problems if any(k in p.lower() for k in kws)]
        out.append({
            "field": f,
            "current_state": ("Evidence in the case: " + " | ".join(ev)) if ev else "No evidence in the case - not stated.",
            "gaps": problems or [f"Not covered in the case: {GUIDE[f]}"],
            "opportunities": [f"Assess: {GUIDE[f]}"],
            "maturity": "Unknown" if n == 0 else ("Low" if n == 1 else "Medium"),
            "basis": "stated" if n else "not stated",
            "sources": [sources[f]] if f in sources else []})
    return {"fields": out}


# ============================== STRATEGIST ===============================
def strategy_heuristic(case: CaseAnalysis, canvas: CanvasAnalysis) -> dict:
    byf = {c.field: c for c in canvas.fields}
    def st(f): return byf[f].current_state if f in byf else "not stated"
    gaps = sorted(canvas.fields, key=lambda c: ({"Unknown": 0, "Low": 1, "Medium": 2, "High": 3}.get(c.maturity, 0)))
    risks = [{"risk": "Plan built on incomplete information", "category": "Pitfall", "severity": "Medium",
              "mitigation": "Validate the missing information listed by the Planner before committing budget."},
             {"risk": "Customer data handled without adequate protection", "category": "Protection / Privacy", "severity": "High",
              "mitigation": "Apply data-protection-by-design (GDPR where applicable); minimise personal data."},
             {"risk": "Change fatigue and limited capacity of a small team", "category": "People", "severity": "Medium",
              "mitigation": "Limit concurrent initiatives; start with quick wins; appoint change champions."}]
    if case.budget_cap:
        risks.append({"risk": "Budget cap may be exceeded by cumulative initiatives", "category": "Project", "severity": "Medium",
                      "mitigation": "Track cumulative spend per phase; defer low-priority initiatives."})
    short = [{"name": f"Close the gap in {c.field}", "canvas_field": c.field,
              "rationale": (c.gaps[0] if c.gaps else "gap"), "priority_score": round(9 - i * 0.8, 1)} for i, c in enumerate(gaps[:7])]
    return {
        "strategic_purpose": case.strategic_purpose or "Not enough information to state a purpose.",
        "why": "; ".join(d.driver for d in case.why_drivers) or "drivers not stated",
        "what": "Priority fields (lowest evidenced maturity first): " + ", ".join(c.field for c in gaps[:4]),
        "how": "Phased roadmap: quick wins and data foundations first, then process automation and new offers.",
        "process": st("Process Engineering"), "people": st("Digital Leadership and Culture"),
        "platform": st("New Technologies") + " | " + st("Cloud and Data"), "partners": "Partners not stated in the case.",
        "project": "Delivered as a portfolio of projects with named owners and phase gates.",
        "product_value": st("Digital Business Development"), "performance_value": "Efficiency and customer KPIs defined per initiative.",
        "planet_value": "Not stated in the case; consider energy use of digital tools.",
        "protection": "Security of systems and data must be addressed before scaling digital channels.",
        "privacy": "Customer personal data requires a lawful basis and minimisation (see Responsible AI chapter).",
        "risks": risks, "shortlist": short,
        "trajectory": "Foundation (0-6 months) -> Build (6-18 months) -> Scale and optimise (18-36 months)."}


# ============================== ROADMAP ==================================
# (key, field, name, description, objective, owner, size, duration, kpis, value, risks, depends_on(keys), quick_win)
T = [
 ("CC1", "Customer Centricity", "Customer journey mapping and feedback loop", "Map key customer journeys and install a lightweight feedback survey after purchase or service.", "Understand digital customer needs per segment", "Customer experience lead", "S", 2, ["Satisfaction/NPS baseline measured within 3 months", "Survey response rate target set after first month (suggested >= 20%)"], "Evidence base for every customer-facing decision", ["Low response rates"], [], True),
 ("CC2", "Customer Centricity", "Personalised offers and loyalty programme", "Use customer data to segment customers and offer personalised services and loyalty rewards.", "Increase repeat business", "Customer experience lead", "M", 6, ["Repeat-purchase rate vs. baseline (target agreed after baseline)", "Share of customers in loyalty programme"], "Higher customer lifetime value", ["Data protection obligations for personal data"], ["CD1"], False),
 ("NT1", "New Technologies", "Technology landscape assessment", "Inventory existing tools and assess fit of platforms, apps and automation options.", "Avoid tool sprawl and select fit-for-purpose technology", "IT / operations lead", "S", 2, ["Tool inventory completed (100% of systems)", "Prioritised shortlist of <= 5 technology candidates"], "Informed technology decisions", ["Scope creep in assessment"], [], True),
 ("NT2", "New Technologies", "Implement or upgrade core business software", "Select and implement/upgrade CRM/ERP-type software integrated with existing systems.", "Support process efficiency long-term", "IT / operations lead", "L", 9, ["Go-live on plan (milestone)", "User adoption >= 80% of target users after 3 months"], "Integrated, scalable systems", ["Integration complexity", "Vendor lock-in"], ["NT1", "PE1"], False),
 ("CD1", "Cloud and Data", "Customer and operational data foundation", "Consolidate customer, order and inventory data in one governed, cloud-based store.", "Enable data-driven decisions and personalisation", "Data / IT lead", "M", 5, ["Share of customer records consolidated (target 100%)", "Data-quality error rate vs. baseline"], "Single source of truth", ["Poor source-data quality", "Privacy compliance"], ["NT1"], False),
 ("CD2", "Cloud and Data", "KPI dashboards and reporting", "Build simple dashboards for sales, customer and process KPIs.", "Monitor transformation progress", "Data / IT lead", "S", 3, ["Dashboard live with >= 5 agreed KPIs", "Monthly reporting cycle reduced vs. baseline"], "Transparent steering of the roadmap", ["Unclear KPI definitions"], ["CD1"], False),
 ("DBD1", "Digital Business Development", "New digital service or subscription pilot", "Design, test and launch a pilot of a new or extended digital service offer.", "Create additional revenue streams", "Business development lead", "M", 6, ["Pilot customers acquired (target set in business case)", "Net revenue of pilot vs. plan"], "New recurring revenue", ["Market acceptance unknown"], ["CC1"], False),
 ("DBD2", "Digital Business Development", "Online channel and partnership expansion", "Open or extend online sales channels and evaluate partnerships.", "Reach new customer segments", "Business development lead", "M", 8, ["Share of sales via digital channels (baseline vs. target)", "Number of active partnerships"], "Wider market reach", ["Channel conflict", "Fulfilment capacity"], ["CD1", "DM1"], False),
 ("PE1", "Process Engineering", "Process mapping and automation candidates", "Map core customer, order and service processes and rank automation candidates.", "Find high-impact, low-effort improvements", "Operations lead", "S", 2, ["Core processes documented (3+ processes)", "Ranked list of automation candidates"], "Evidence-based automation plan", ["Staff time for workshops"], [], True),
 ("PE2", "Process Engineering", "Automate order, service and invoicing workflows", "Automate the highest-ranked workflows and integrate with core software.", "Reduce manual effort and errors", "Operations lead", "L", 8, ["Process cycle time vs. baseline", "Manual handling steps removed per process"], "Lower operating cost, fewer errors", ["Resistance to change", "Automation of unclear processes"], ["PE1", "NT2"], False),
 ("DLC1", "Digital Leadership and Culture", "Digital skills training and change champions", "Train staff on new tools and appoint change champions.", "Build capability and acceptance", "HR / management", "S", 4, ["Share of staff trained (target 100%)", "Employee satisfaction survey vs. baseline"], "Faster adoption of new tools", ["Training time competes with operations"], [], True),
 ("DLC2", "Digital Leadership and Culture", "Digital steering and governance", "Set up a small digital steering group with quarterly reviews and decision rights.", "Keep transformation governed and on track", "Managing director / owner", "S", 3, ["Quarterly steering meetings held (4 per year)", "Decisions logged with owners"], "Accountability and focus", ["Leadership bandwidth"], [], False),
 ("DM1", "Digital Marketing", "Digital marketing foundation", "Refresh website, search presence and a content calendar for social channels.", "Increase digital visibility", "Marketing lead", "S", 3, ["Website visits vs. baseline", "Content published per month (target set)"], "Stronger online presence", ["Content production capacity"], [], True),
 ("DM2", "Digital Marketing", "Data-driven campaigns and community building", "Run segmented campaigns from the customer database and build an online community.", "Convert and retain customers digitally", "Marketing lead", "M", 6, ["Campaign conversion rate vs. baseline", "Community size and monthly engagement rate"], "Lower acquisition cost, higher loyalty", ["Privacy / consent requirements"], ["CD1", "DM1"], False),
]
SIZE_BUDGET = {"S": (5000, 15000), "M": (15000, 50000), "L": (50000, 150000)}


def roadmap_heuristic(case: CaseAnalysis, canvas: CanvasAnalysis, strategy: Strategy, biz: BusinessInput,
                      n_initiatives: int = 8) -> dict:
    text = biz.full_text()
    _, scale = company_scale(text)
    cur = biz.currency
    need = {}
    for c in canvas.fields:
        kws = FIELD_KEYWORDS[c.field]
        score = sum(any(k in (p + " ").lower() for k in kws) for p in case.problems + case.objectives) * 2
        score += {"Unknown": 1.5, "Low": 1.0, "Medium": 0.3}.get(c.maturity, 0)
        need[c.field] = score
    ranked = sorted(T, key=lambda t: -(need.get(t[1], 0) + (0.6 if t[12] else 0) - 0.1 * T.index(t)))
    chosen: list = []
    keymap = {t[0]: t for t in T}
    for t in ranked:
        if len(chosen) >= n_initiatives:
            break
        if t not in chosen:
            for d in t[11]:  # dependencies must be present
                if keymap[d] not in chosen:
                    chosen.append(keymap[d])
            if t not in chosen:
                chosen.append(t)
    chosen = chosen[: n_initiatives + 2]
    cap = case.budget_cap
    def tot(): return sum(sum(SIZE_BUDGET[t[6]]) / 2 * scale for t in chosen)  # midpoint vs cap
    while cap and tot() > cap and len(chosen) > 4:
        removable = [t for t in reversed(chosen) if not any(t[0] in o[11] for o in chosen)]
        if not removable:
            break
        chosen.remove(removable[0])
    ids = {t[0]: f"I{i + 1}" for i, t in enumerate(chosen)}
    start, end = {}, {}
    for t in chosen:  # chosen is dependency-first by construction except reorders; resolve iteratively
        pass
    pending = list(chosen)
    guard = 0
    while pending and guard < 100:
        guard += 1
        for t in list(pending):
            deps = [d for d in t[11] if d in ids]
            if all(d in end for d in deps):
                s = max([end[d] for d in deps], default=0)
                if not deps and not t[12]:
                    s = 1 + len(start) // 3          # stagger independent non-quick-win starts
                start[t[0]], end[t[0]] = s, s + t[7]
                pending.remove(t)
    inits = []
    for rank, t in enumerate(chosen):
        s = start.get(t[0], 0)
        lo, hi = SIZE_BUDGET[t[6]]
        inits.append({
            "id": ids[t[0]], "name": t[2], "description": t[3], "canvas_field": t[1], "objective": t[4],
            "priority": "High" if rank < max(2, len(chosen) // 3) else ("Medium" if rank < 2 * len(chosen) // 3 else "Low"),
            "phase": PHASES[0] if s < 6 else PHASES[1] if s < 18 else PHASES[2], "start_month": s, "duration_months": t[7],
            "budget_low": round(lo * scale, -2), "budget_high": round(hi * scale, -2),
            "budget_basis": f"Indicative size-{t[6]} planning range (rule-based, scale x{scale:g}); validate with quotes.",
            "owner_role": t[5], "resources": ["Internal project time", "Budget owner approval"] + (["External vendor / consultant"] if t[6] == "L" else []),
            "dependencies": [ids[d] for d in t[11] if d in ids], "kpis": t[8], "expected_value": t[9], "risks": t[10],
            "framework_links": [f"Digital Transformation Canvas: {t[1]} (Peter, 2018)"], "quick_win": t[12]})
    inits.sort(key=lambda i: (i["start_month"], i["id"]))
    ms = []
    for i in inits:
        if i["priority"] == "High" or i["quick_win"]:
            ms.append({"name": f"{i['name']} completed", "month": i["start_month"] + i["duration_months"], "phase": i["phase"], "initiative_ids": [i["id"]]})
    for m, ph in ((6, PHASES[0]), (18, PHASES[1]), (36, PHASES[2])):
        ms.append({"name": f"Phase gate: review of {ph.split(' (')[0].lower()} results", "month": m, "phase": ph,
                   "initiative_ids": [i["id"] for i in inits if i["phase"] == ph]})
    ms.sort(key=lambda m: m["month"])
    return {"title": f"Digital Transformation Roadmap - {biz.company_name}",
            "vision": case.strategic_purpose, "currency": cur, "horizon_months": 36,
            "assumptions": ["Budgets are rule-based size ranges, not quotes.", "Months are counted from project start.",
                            "Company facts not present in the case were not assumed."] + ([f"Stated budget cap respected: {cap:,.0f} {cur}"] if cap else []),
            "initiatives": inits, "milestones": ms}


# ============================== EVALUATION ===============================
def _has_cycle(inits: list[Initiative]) -> bool:
    graph = {i.id: [d for d in i.dependencies] for i in inits}
    state = {}
    def dfs(n):
        state[n] = 1
        for m in graph.get(n, []):
            if state.get(m) == 1 or (m in graph and state.get(m) is None and dfs(m)):
                return True
        state[n] = 2
        return False
    return any(state.get(n) is None and dfs(n) for n in graph)


def evaluate_roadmap(rm: Roadmap, case: CaseAnalysis | None, source_text: str, context_text: str = "") -> Evaluation:
    """Real, deterministic consistency checks (no LLM)."""
    issues: list[Issue] = []
    def add(sev, cat, msg, iid=""): issues.append(Issue(severity=sev, category=cat, message=msg, initiative_id=iid))
    inits = rm.initiatives
    ids = {i.id for i in inits}
    if not inits:
        add("High", "Completeness", "The roadmap contains no initiatives.")
    if len(ids) != len(inits):
        add("High", "Consistency", "Duplicate initiative ids.")
    for i in inits:
        for fld in ("description", "objective", "owner_role", "expected_value"):
            if not getattr(i, fld).strip():
                add("Medium", "Completeness", f"Missing {fld.replace('_', ' ')}.", i.id)
        if not i.kpis:
            add("High", "Completeness", "No KPIs defined.", i.id)
        elif not any(re.search(r"\d|%|baseline|vs\.|target|milestone", k, re.I) for k in i.kpis):
            add("Low", "Measurability", "KPIs are not measurable (no number, target or baseline).", i.id)
        if i.budget_low is None or i.budget_high is None:
            add("Medium", "Budget", "No budget/effort estimate.", i.id)
        elif i.budget_high < i.budget_low:
            add("High", "Budget", "Budget high < low.", i.id)
        if i.duration_months < 1 or i.duration_months > 36:
            add("Medium", "Realism", f"Unrealistic duration ({i.duration_months} months).", i.id)
        if i.end_month > rm.horizon_months:
            add("Medium", "Consistency", "Initiative ends after the roadmap horizon.", i.id)
        expected = PHASES[0] if i.start_month < 6 else PHASES[1] if i.start_month < 18 else PHASES[2]
        if i.phase != expected:
            add("Low", "Consistency", f"Phase '{i.phase}' does not match start month {i.start_month}.", i.id)
        if not i.framework_links:
            add("Medium", "Framework alignment", "Initiative is not linked to any framework dimension/source.", i.id)
        if i.canvas_field not in CANVAS_FIELDS:
            add("Medium", "Framework alignment", f"Unknown canvas field '{i.canvas_field}'.", i.id)
        for d in i.dependencies:
            if d not in ids:
                add("High", "Consistency", f"Depends on unknown initiative {d}.", i.id)
            else:
                dep = next(x for x in inits if x.id == d)
                if i.start_month < dep.end_month:
                    add("Medium", "Consistency", f"Starts (month {i.start_month}) before dependency {d} ends (month {dep.end_month}).", i.id)
        # unsupported numeric claims: percentages in free text that appear nowhere in the case/context
        for txt in [i.expected_value, i.objective, i.description]:
            for num in re.findall(r"\d+(?:\.\d+)?\s?%", txt):
                if num.replace(" ", "") not in (source_text + context_text).replace(" ", ""):
                    add("Medium", "Unsupported claim", f"Figure '{num}' does not appear in the business input or retrieved sources - verify or remove.", i.id)
    if _has_cycle(inits):
        add("High", "Consistency", "Circular dependencies detected.")
    # budget vs cap
    total_hi = sum(i.budget_high or 0 for i in inits)
    cap = case.budget_cap if case else None
    total_lo = sum(i.budget_low or 0 for i in inits)
    if cap and total_lo > cap:
        add("High", "Budget", f"Total lower-bound budget {total_lo:,.0f} exceeds the stated cap {cap:,.0f}.")
    elif cap and total_hi > cap:
        add("Medium", "Budget", f"Upper budget range {total_hi:,.0f} exceeds the stated cap {cap:,.0f}; the lower range fits - monitor spend.")
    # capacity: concurrent initiatives per owner
    for role in {i.owner_role for i in inits if i.owner_role}:
        for m in range(0, rm.horizon_months):
            live = [i for i in inits if i.owner_role == role and i.start_month <= m < i.end_month]
            if len(live) > 3:
                add("Medium", "Realism", f"'{role}' has {len(live)} concurrent initiatives around month {m}.")
                break
    if inits and not any(i.quick_win for i in inits):
        add("Low", "Completeness", "No quick win identified.")
    covered = {i.canvas_field for i in inits}
    cov = {f: (f in covered) for f in CANVAS_FIELDS}
    uncovered = [f for f, ok in cov.items() if not ok]
    if uncovered:
        add("Low", "Framework alignment", "Canvas fields without initiative: " + ", ".join(uncovered) + " (acceptable if justified by the analysis).")
    if not any(re.search(r"privacy|protection|gdpr|security", (i.name + i.description + " ".join(i.risks)).lower()) for i in inits):
        add("Medium", "Framework alignment", "No explicit protection/privacy consideration (Elia et al., 2024 pitfalls).")
    missing = list(case.missing_information) if case else []
    pen = {"High": 12, "Medium": 5, "Low": 2}
    score = max(0.0, 100.0 - sum(pen.get(i.severity, 5) for i in issues))
    def dim(cats):
        s = [i for i in issues if i.category in cats]
        return max(0.0, 100.0 - sum(pen.get(i.severity, 5) for i in s))
    return Evaluation(
        overall_score=round(score, 1),
        dimension_scores={"Completeness": dim({"Completeness", "Measurability"}), "Consistency": dim({"Consistency"}),
                          "Budget realism": dim({"Budget", "Realism"}), "Framework alignment": dim({"Framework alignment"}),
                          "Evidence / unsupported claims": dim({"Unsupported claim"})},
        issues=issues, missing_information=missing,
        recommendations=sorted({"Address all High severity issues before presenting the roadmap."} if any(i.severity == "High" for i in issues) else set()),
        framework_coverage=cov, method="deterministic")


def repair_roadmap(rm: Roadmap) -> tuple[Roadmap, list[str]]:
    """Deterministic repairs (used as the rule-based refinement and as post-processing of LLM output)."""
    log = []
    ids = {i.id for i in rm.initiatives}
    for n, i in enumerate(rm.initiatives):
        if not i.id:
            i.id = f"I{n + 1}"
            log.append(f"assigned id {i.id}")
    ids = {i.id for i in rm.initiatives}
    for i in rm.initiatives:
        bad = [d for d in i.dependencies if d not in ids or d == i.id]
        if bad:
            i.dependencies = [d for d in i.dependencies if d in ids and d != i.id]
            log.append(f"{i.id}: removed invalid dependencies {bad}")
        if i.budget_low is not None and i.budget_high is not None and i.budget_high < i.budget_low:
            i.budget_low, i.budget_high = i.budget_high, i.budget_low
            log.append(f"{i.id}: swapped budget bounds")
        i.duration_months = max(1, min(36, i.duration_months))
    by = {i.id: i for i in rm.initiatives}
    for _ in range(len(by) + 1):  # push starts after dependencies (iterative relaxation)
        changed = False
        for i in rm.initiatives:
            need = max([by[d].end_month for d in i.dependencies], default=0)
            if i.start_month < need:
                log.append(f"{i.id}: start moved {i.start_month}->{need} (after dependencies)")
                i.start_month, changed = need, True
        if not changed:
            break
    for i in rm.initiatives:
        i.phase = PHASES[0] if i.start_month < 6 else PHASES[1] if i.start_month < 18 else PHASES[2]
    return rm, log
