// Builds documentation/Project_Presentation.pptx + Presentation_Script.md  (node tools/build_presentation.js)
const pptxgen = require("pptxgenjs");
const fs = require("fs"), path = require("path");
const root = path.resolve(__dirname, ".."), doc = path.join(root, "documentation");
const exp = JSON.parse(fs.readFileSync(path.join(doc, "experiments.json")));
const NAVY = "0B2545", TEAL = "13A89E", BLUE = "2563EB", GREY = "5B6B7F", LIGHT = "EEF3F8", WHITE = "FFFFFF", AMBER = "B26A00";
const F = "Calibri";
const pres = new pptxgen(); pres.layout = "LAYOUT_16x9"; pres.title = "Multi-Agent, Multi-LLM RAG for Digital Transformation Roadmaps";
const script = [];
let n = 0;
function slide(title, notes, sub) {
  const s = pres.addSlide(); n++; s.background = { color: WHITE };
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 0.12, h: 5.625, fill: { color: TEAL }, line: { color: TEAL } });
  s.addText(title, { x: 0.5, y: 0.28, w: 9, h: 0.6, fontFace: F, fontSize: 26, bold: true, color: NAVY, margin: 0, isTextBox: true });
  if (sub) s.addText(sub, { x: 0.5, y: 0.85, w: 9, h: 0.3, fontFace: F, fontSize: 12.5, color: GREY, margin: 0, isTextBox: true });
  s.addText(`${n}`, { x: 9.2, y: 5.2, w: 0.5, h: 0.25, fontFace: F, fontSize: 9, color: GREY, align: "right", margin: 0, isTextBox: true });
  s.addNotes(notes); script.push({ n, title, notes });
  return s;
}
function bullets(s, items, o = {}) {
  s.addText(items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: 7 } })),
    Object.assign({ x: 0.5, y: 1.35, w: 9, h: 3.7, fontFace: F, fontSize: 16, color: NAVY, valign: "top", margin: 0, isTextBox: true }, o));
}
function card(s, x, y, w, h, head, body, accent = TEAL) {
  s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: LIGHT }, line: { color: "D5DEE8", width: 0.75 } });
  s.addShape(pres.shapes.RECTANGLE, { x, y, w: 0.07, h, fill: { color: accent }, line: { color: accent } });
  s.addText(head, { x: x + 0.2, y: y + 0.1, w: w - 0.3, h: 0.35, fontFace: F, fontSize: 13.5, bold: true, color: NAVY, margin: 0, isTextBox: true });
  s.addText(body, { x: x + 0.2, y: y + 0.48, w: w - 0.3, h: h - 0.55, fontFace: F, fontSize: 11.5, color: "33475B", valign: "top", margin: 0, isTextBox: true });
}

// 1 Title
{ const s = pres.addSlide(); n++; s.background = { color: NAVY };
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 0.25, h: 5.625, fill: { color: TEAL }, line: { color: TEAL } });
  s.addText("Multi-Agent, Multi-LLM RAG System for Digital Transformation Roadmap Generation", { x: 0.7, y: 1.1, w: 8.6, h: 1.7, fontFace: F, fontSize: 32, bold: true, color: WHITE, margin: 0, isTextBox: true });
  s.addText("Part 1: system and prototype  |  Part 2: Responsible AI, ethics and governance", { x: 0.7, y: 3.0, w: 8.6, h: 0.4, fontFace: F, fontSize: 16, color: "BFD3E6", margin: 0, isTextBox: true });
  s.addText("Multi-LLM Architectures & Eco-Responsible AI  |  MSc AI (M2), ECE Paris  |  Prof. Sarah Malaeb  |  2026-27\nGroup members: ____________________", { x: 0.7, y: 4.2, w: 8.6, h: 0.7, fontFace: F, fontSize: 12, color: "BFD3E6", margin: 0, isTextBox: true });
  const notes = "Introduce the team and the problem in one sentence: we built a prototype that turns a company description into a digital transformation roadmap using local RAG, six agents and several LLMs. Mention that the talk covers the system (Part 1) and the Responsible AI extension (Part 2), then a live demo.";
  s.addNotes(notes); script.push({ n, title: "Title", notes }); }

// 2 Business problem
{ const s = slide("The business problem", "Small and medium companies know they must digitise but lack a structured method. Input is vague and narrative. Consultants use frameworks; our system applies them systematically. The Bikeshop document is only a business INPUT used for the demo, not a template for the output.", "From a vague case to an actionable roadmap");
  card(s, 0.5, 1.4, 2.9, 2.3, "Input is unstructured", "A free-text description or a company document: partial, narrative, sometimes contradictory.");
  card(s, 3.55, 1.4, 2.9, 2.3, "Frameworks exist, use is hard", "Wade (2015), Peter (2018), Elia et al. (2024) need expertise to apply consistently.", BLUE);
  card(s, 6.6, 1.4, 2.9, 2.3, "Output must be usable", "Initiatives with priority, phase, owner, budget range, dependencies and KPIs - not free text.", AMBER);
  s.addText("Research question: how can LLMs, local RAG, multi-agent reasoning and multi-LLM routing produce a credible roadmap from a business case and a framework corpus?", { x: 0.5, y: 4.0, w: 9, h: 0.9, fontFace: F, fontSize: 14, italic: true, color: NAVY, margin: 0, isTextBox: true }); }

// 3 Objectives
{ const s = slide("Project objectives", "These are the assignment requirements translated into engineering goals. Emphasise the free-tier and 8 GB RAM constraint, which shaped every choice: lightweight embeddings, persistent index, caching, small models first.");
  bullets(s, ["Working prototype with separated layers: UI, services, agents, RAG, LLM", "Corpus indexed once and reloaded (persistent vector database)", "Six agents: Planner, Retrieval, Canvas, Strategist, Roadmap Generator, Evaluator", "Multi-LLM routing with at least two different model families, and fallback", "Fewer calls: templates, capped context, caches, conditional agents, two-stage generation", "Free tiers and 8 GB RAM; labelled demo mode without API keys", "Part 2: Responsible AI analysis with an honest limits assessment"]); }

// 4 Frameworks
{ const s = slide("Reference frameworks", "Wade gives the why, what, how backbone. Peter gives seven action fields with guiding questions. Elia et al. add purpose, the 4Ps plus project, value and pitfalls such as protection and privacy. Together they drive the agents. The Bikeshop roadmap is excluded from the index on purpose.", "The three documents form the knowledge base");
  card(s, 0.5, 1.4, 2.9, 3.3, "Wade (2015)", "Why / What / How to transform.\nTransformation as a journey driven by customers, competition, technology and disruption.\n\nUsed by: Planner, Strategist.");
  card(s, 3.55, 1.4, 2.9, 3.3, "Peter (2018)", "Digital Transformation Canvas, 7 action fields: Customer Centricity, New Technologies, Cloud and Data, Digital Business Development, Process Engineering, Leadership and Culture, Digital Marketing.\n\nUsed by: Canvas agent.", BLUE);
  card(s, 6.6, 1.4, 2.9, 3.3, "Elia et al. (2024)", "Purpose; Process, People, Platform, Partners, Project; Product, Performance, Planet; Protection, Privacy.\n\nUsed by: Strategist, Evaluator.", AMBER); }

// 5 Architecture
{ const s = slide("System architecture", "Walk through the figure left to right. The UI only talks to a service layer, which makes a REST API a thin addition later. Every LLM call goes through one ModelManager that routes, caches, retries and records. Retrieval is deliberately non-generative: zero LLM calls.", "Layered, modular, API-ready");
  s.addImage({ path: path.join(doc, "report_src", "fig_architecture.png"), x: 0.5, y: 1.3, w: 9, h: 3.85, sizing: { type: "contain", w: 9, h: 3.85 } }); }

// 6 RAG
{ const s = slide("RAG pipeline", `Corpus processing happens once. In our measured run ${exp.chunks} chunks were built in ${exp.index_build_s} s and reloaded in ${exp.index_reload_s} s on later starts. Be transparent: in our build environment only the lexical fallback embedder could run, so semantic MiniLM retrieval is implemented but was not measured. Context is capped and every passage carries citation and page.`, "Index once, reload, retrieve a small cited context");
  const steps = ["PDF ingestion\nPyMuPDF + cleaning", "Chunking\n900 chars, 150 overlap\npage + source metadata", "Embeddings\nMiniLM (preferred)\nlexical fallback", "FAISS index\npersisted with manifest\n+ corpus fingerprint", "Retrieval\n11 queries, cached\nbudgeted context"];
  steps.forEach((t, i) => { const x = 0.5 + i * 1.82; s.addShape(pres.shapes.RECTANGLE, { x, y: 1.5, w: 1.65, h: 1.5, fill: { color: i % 2 ? LIGHT : "DDF3F1" }, line: { color: "D5DEE8" } });
    s.addText(t, { x: x + 0.05, y: 1.55, w: 1.55, h: 1.4, fontFace: F, fontSize: 11, color: NAVY, align: "center", valign: "middle", margin: 0, isTextBox: true }); });
  bullets(s, [`Measured: ${exp.chunks} chunks from ${exp.documents.length} documents; build ${exp.index_build_s} s, reload ${exp.index_reload_s} s`, "Rebuild only if the corpus fingerprint or embedder changes (or on request)", "Bikeshop document classified as business input and never indexed", "Honest limit: semantic MiniLM retrieval not measured in this build"], { y: 3.3, h: 1.8, fontSize: 14 }); }

// 7 Agents
{ const s = slide("Multi-agent architecture", "Each agent has a role, a system prompt, a template, a Pydantic output and error handling. The Retrieval agent uses no LLM. The Evaluator runs real deterministic checks every time, and an LLM critique only when it adds value. The evaluator never invents missing company data; it lists it as missing.", "Six specialised agents, structured outputs");
  const rows = [["Agent", "Responsibility", "Output"], ["Planner", "Facts, problems, objectives, drivers (WHY), missing info", "CaseAnalysis"], ["Retrieval", "Local semantic search, framework classification, compact context", "RetrievalResult"], ["Canvas", "Seven action fields: state, gaps, maturity, sources", "CanvasAnalysis"], ["Strategist", "Purpose, 4Ps + Project, value, pitfalls, risks, priorities", "Strategy"], ["Roadmap Generator", "Draft then refinement; phases, budget, owners, KPIs", "Roadmap"], ["Evaluator", "Consistency, budgets, unsupported claims, coverage", "Evaluation"]];
  s.addTable(rows.map((r, i) => r.map((c) => ({ text: c, options: { bold: i === 0, color: i === 0 ? WHITE : NAVY, fill: { color: i === 0 ? NAVY : (i % 2 ? WHITE : LIGHT) }, fontFace: F, fontSize: 12 } }))), { x: 0.5, y: 1.35, w: 9, colW: [1.9, 5.2, 1.9], border: { type: "solid", color: "D5DEE8", pt: 0.5 }, rowH: 0.42 }); }

// 8 Routing
{ const s = slide("Multi-LLM routing", "The router scores every available model: quality fit, latency, mode bias, context fit and a small penalty for earlier calls on the same model to spread free quotas. Required quality comes from complexity and criticality. Each decision has a visible reason. Models are different families: Gemini Flash-Lite and Flash, Llama 3.3 70B and 3.1 8B on Groq, optional Llama 3.2 3B via Ollama. Quality and latency scores are configurable assumptions, not benchmarks. Live providers were tested only with mocks.", "Explicit, explainable, with fallback");
  card(s, 0.5, 1.4, 4.4, 1.7, "Decision inputs", "Task type, complexity, criticality, availability, latency, token fit, optimisation mode (economy / balanced / quality).");
  card(s, 5.1, 1.4, 4.4, 1.7, "Fallback", "Retry with backoff on 429/5xx/timeouts. Auth or quota errors disable the model; next model in chain. All fail: rule-based output flagged degraded.", BLUE);
  const rows = [["Step", "Needs", "Tier"], ["Planner, summarisation", "extraction", "economy / local"], ["Canvas analysis", "analysis", "economy / mid"], ["Strategist", "strategy", "strong"], ["Roadmap draft", "generation", "economy"], ["Roadmap refinement", "final deliverable", "strong"]];
  s.addTable(rows.map((r, i) => r.map((c) => ({ text: c, options: { bold: i === 0, color: i === 0 ? WHITE : NAVY, fill: { color: i === 0 ? NAVY : (i % 2 ? WHITE : LIGHT) }, fontFace: F, fontSize: 11.5 } }))), { x: 0.5, y: 3.3, w: 9, colW: [3.4, 2.8, 2.8], border: { type: "solid", color: "D5DEE8", pt: 0.5 }, rowH: 0.3 }); }

// 9 Optimization
{ const s = slide("Optimization and Green AI", `All numbers here are real measurements from demo mode. They show engineering effects, not LLM savings: in live mode the avoided calls would be real LLM calls. A repeated run in quality mode was served from cache (${exp.repeat_run_quality.cached_calls} cached calls). Cost is not estimated because we use free tiers and have no verified prices; tokens appear only when a provider reports them.`, "Fewer, smaller, reused calls");
  card(s, 0.5, 1.4, 4.4, 3.5, "Implemented", "Persistent vector index\nShared prompt templates\nCapped RAG context (3,500 chars)\nRetrieval cache + agent-output cache\nRouting by complexity and criticality\nConditional condensation, refinement, critique\nTwo-stage generation: draft economical, refine strong\nRetry/backoff, call/time/token tracking");
  card(s, 5.1, 1.4, 4.4, 3.5, "Measured (demo mode)", `Index build ${exp.index_build_s} s, reload ${exp.index_reload_s} s\nRefinement skipped when no blocking issue: 1 call saved\nRepeat run: ${exp.repeat_run_quality.cached_calls} of ${exp.pipeline.quality.model_calls_recorded} calls from cache\nCost: not estimated (free tier, no verified prices)\nEnergy: not measured\n\nGreen recommendations: economy mode first, reuse cache, small models for extraction.`, BLUE); }

// 10 Demo
{ const s = slide("Application demonstration", "Run the live demo in this order. If no API keys are available, say clearly that demo mode is rule-based. Show: overview, load the Bikeshop example, run the analysis, open RAG Explorer, Agent Workspace with models and reasons, the analysis page, the roadmap with Gantt and exports, then Model Management.", "Concrete use case: Alexandra's Bikeshop");
  bullets(s, ["1  Overview: vector DB status, providers, agent status", "2  New Analysis: load the Bikeshop document, choose mode, run", "3  RAG Explorer: passages, scores, source documents", "4  Agent Workspace: role, model, routing reason, time per agent", "5  Transformation Analysis: Why/What/How, 7 canvas fields, pillars, risks", "6  Roadmap: Gantt, budget by phase, KPIs, evaluator findings, CSV/PDF export", "7  Model Management: providers, routing preview, fallback policy"], { fontSize: 15 }); }

// 11 Roadmap example
{ const s = slide("Generated roadmap example", "Be explicit: this roadmap was produced by the rule-based demo mode on the Bikeshop input. It shows the structure and the evaluator, not LLM reasoning. Budgets are size-based indicative ranges. With API keys the same pipeline calls real models.", "Demo-mode output (rule-based, not an LLM)");
  s.addImage({ path: path.join(doc, "report_src", "fig_gantt.png"), x: 0.5, y: 1.3, w: 6.2, h: 3.4, sizing: { type: "contain", w: 6.2, h: 3.4 } });
  card(s, 6.9, 1.4, 2.6, 3.3, "What it contains", "8 initiatives with priority, phase, start/duration, budget range, owner, dependencies, KPIs, risks and framework links.\n\nEvaluator: deterministic checks, score and findings.", AMBER); }

// 12 RAI challenges
{ const s = slide("Responsible AI challenges (Part 2)", "We adopt the posture of a Responsible AI consultant. The nine areas required by the assignment each affect the roadmaps. Highlight hallucination: a fabricated percentage in a roadmap could justify an investment. Privacy: free-tier APIs are not suitable for confidential or personal data. Say that nothing in Part 2 is implemented except the listed MVP controls.", "Risks that change the roadmap, not only the code");
  const items = [["Bias and fairness", "Western-centric frameworks; model assumptions about size and region"], ["Hallucination", "Invented KPIs, vendors, percentages despite RAG"], ["Explainability", "Why was this initiative prioritised?"], ["Privacy / GDPR", "Personal data to external APIs; free tiers"], ["Accountability + oversight", "Named owner, approval, audit trail; automation bias"], ["AI Act", "Classify the use case; transparency; legal review required"], ["Security", "Prompt injection via documents, corpus poisoning, keys"], ["Environment", "Multiple calls per run; energy unmeasured"]];
  items.forEach((it, i) => { const col = i % 2, row = Math.floor(i / 2); card(s, 0.5 + col * 4.6, 1.35 + row * 0.95, 4.4, 0.85, it[0], it[1]); }); }

// 13 Governance architecture
{ const s = slide("Proposed governance architecture", "Green boxes exist. Pink and yellow boxes are proposed extensions: Ethics Agent, Governance and compliance layer, Bias detection, Explainability dashboard, risk scoring that decides how deep the human review must be, a human validation workflow, audit logs and eco-routing. Governance roles: executive sponsor, product owner, requester, approver, DPO, security, legal, platform engineer, internal audit. We never claim compliance: the layer prepares assessments for legal staff.", "Proposed, not implemented");
  s.addImage({ path: path.join(doc, "report_src", "fig_governance.png"), x: 0.5, y: 1.3, w: 9, h: 3.2, sizing: { type: "contain", w: 9, h: 3.2 } });
  s.addText("Governance: sponsor, product owner, approver, DPO, security, legal, audit. Standards for orientation: NIST AI RMF, ISO/IEC 42001. Compliance requires legal assessment.", { x: 0.5, y: 4.6, w: 9, h: 0.6, fontFace: F, fontSize: 12, color: GREY, margin: 0, isTextBox: true }); }

// 14 Limitations
{ const s = slide("Limitations and path to enterprise grade", "Be candid. We could not run live API calls while building, so the provider code is tested with mocks only; the first step after submission is a live validation. Semantic embeddings were not measured; the demo roadmap is rule-based. Enterprise grade needs: claim-level grounding, provenance, local or private deployment option, PII redaction, authentication and RBAC, human validation workflow, monitoring and audit, expert-rated test set.", "What we did not prove, and what comes next");
  card(s, 0.5, 1.4, 4.4, 3.5, "Current limits", `${"Live providers tested with mocks only"}\nMiniLM semantic retrieval not measured\nDemo roadmap is rule-based\nNo expert-rated quality benchmark\nHallucination risk remains; no human validation\nExternal API dependency and privacy exposure\nNo authentication; no REST API\nEnergy not measured`, AMBER);
  card(s, 5.1, 1.4, 4.4, 3.5, "Next steps", "Validate with live Gemini / Groq keys on several cases\nMeasure retrieval with MiniLM and a labelled set\nClaim-level citation checking\nHuman validation workflow and audit log\nPII redaction and local-only mode\nFastAPI layer over AnalysisService\nExpert evaluation of generated roadmaps", TEAL); }

// 15 Conclusion
{ const s = slide("Conclusion", `Summarise: a modular prototype that grounds agents in a persistent local index, routes across models, reduces calls and exposes everything in a dashboard, tested with ${"43"} automated tests. Added value: engineering rigour and honest evidence. The key open item is validation with real LLMs. Finish by inviting questions and the live demo.`, "What the project delivers");
  bullets(s, ["Frameworks applied through six agents, grounded in a persistent local index", "Explainable multi-LLM routing with fallback and visible decisions", "Measured optimisation: index reuse, caching, conditional refinement", "9-page dashboard with CSV and PDF export; demo mode clearly labelled", "Responsible-AI-by-design roadmap: from MVP to governed enterprise solution", "Honest status: automated tests pass; live provider and semantic retrieval validation remain"], { fontSize: 16 }); }

pres.writeFile({ fileName: path.join(doc, "Project_Presentation.pptx") }).then(() => {
  const md = ["# Presentation script (15 minutes)\n", "Suggested timing: slides 1-4 (3 min), 5-9 (5 min), 10-11 demo (3 min), 12-13 (2.5 min), 14-15 (1.5 min). Share the slides among all group members.\n"]
    .concat(script.map((x) => `## Slide ${x.n}: ${x.title}\n${x.notes}\n`));
  fs.writeFileSync(path.join(doc, "Presentation_Script.md"), md.join("\n"));
  console.log("slides:", n);
});
