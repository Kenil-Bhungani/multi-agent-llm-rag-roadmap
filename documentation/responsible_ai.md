# Responsible AI, Ethics and Governance Strategy (Part 2)

This document answers one question: *how can the current multi-agent architecture evolve toward a Responsible-AI-by-Design architecture?* It is a research and design extension. **Nothing in sections 2-5 is implemented in the MVP**; section 6 lists exactly what is implemented today. Legal statements are orientation only: actual compliance with the GDPR or the EU AI Act requires assessment by qualified legal and compliance staff for the concrete deployment.

## 1. Risk landscape

The system takes confidential company information, retrieves framework passages, and lets LLMs produce strategic advice with budgets and timelines. Executives may act on that advice, so the risks are not only technical.

| Domain | Main risk for this system | Where it appears |
|---|---|---|
| Ethical | Confident but ungrounded advice nudges decisions about jobs, investment and customers | Strategist, Roadmap Generator |
| Legal | Personal data in uploaded documents sent to third-party LLM APIs; AI Act transparency duties; IP in uploaded documents | Input, LLM providers |
| Governance | Nobody clearly owns the output; no approval trail | Whole pipeline |
| Societal | Roadmaps that implicitly favour automation over people (job impact, skills) | Process Engineering, People pillar |
| Environmental | Several LLM calls per analysis, repeated re-runs, large models used where small ones suffice | Router, Orchestrator |
| Security | Prompt injection through uploaded documents, key leakage, poisoned corpus | Upload, RAG, providers |

## 2. How each issue affects the architecture and the roadmaps

**Bias and fairness.** The corpus contains three Western-centric management frameworks and an SME example, so retrieved guidance reflects those assumptions. LLMs carry training-data bias (Mehrabi et al., 2021) and may assume company size, sector or culture, producing initiatives that fit large European firms better than, for instance, a family business in another context. In a roadmap this shows up as defaults (cloud first, automation first, English-language tooling) and as under-weighting of staff and customer groups. Mitigation: a bias-detection module that checks initiatives for undeclared assumptions, tests the same case under paraphrased and counterfactual descriptions (changing size, region, workforce profile) and reports unstable recommendations.

**Hallucinations.** Hallucination is well documented in natural-language generation (Ji et al., 2023). RAG reduces it by grounding the model in retrieved passages (Lewis et al., 2020) but does not remove it: the model can still invent a KPI baseline, a vendor, a percentage or a company fact. A fabricated "30% cost reduction" in a roadmap could justify an investment. The MVP partly addresses this: the Evaluator flags percentages that appear neither in the case nor in the retrieved passages, and missing facts are listed as missing. A fuller design adds claim-level verification: every statement in the roadmap is linked to a source span (case text or passage) with a support score, and unsupported claims are marked or removed.

**Explainability.** The pipeline is decomposed into agents, which helps, but the user cannot yet see why an initiative was prioritised. An explainability dashboard would show, for each initiative, the case evidence, the canvas field, the retrieved passages, the agent and model that produced it, and the priority drivers, so a reviewer can contest it.

**Privacy and GDPR.** Business documents may contain personal data (employee names, customer lists). Sending them to external APIs is a transfer to a processor and needs a lawful basis, data-processing agreements, minimisation and, outside the EU, a transfer mechanism. Free-tier consumer APIs may use inputs to improve their services under their terms, which is unsuitable for confidential or personal data; enterprise terms must be checked. Mitigation: a PII-detection and redaction step before any external call, a local-only mode (Ollama) for sensitive inputs, retention limits on cache and history, and a record of processing activities.

**Accountability.** An AI cannot be accountable. The company needs a named business owner of every roadmap, an approval step, and an audit trail linking each output to its inputs, prompts, model versions and corpus version.

**Human oversight.** Roadmaps are decision support, never decisions. Oversight must be real: reviewers need the evidence, the ability to edit or reject, and enough time. Automation bias (accepting a fluent output) is the main failure mode.

**EU AI Act.** The Act (Regulation (EU) 2024/1689) is risk-based. A tool that drafts strategy roadmaps is most plausibly outside the high-risk categories, but this depends on use: if outputs were used to make employment, worker-management or credit decisions, high-risk obligations could apply. Transparency obligations (users must know they interact with AI and AI-generated content may need to be identifiable), AI-literacy duties for staff, and obligations of general-purpose model providers also matter, with application dates that are staged and may be amended. The company must classify the use case, document the intended purpose, and revisit the classification when the use changes. This is a classification workflow to run with legal counsel, not a conclusion the MVP can draw.

**Security and robustness.** Threats follow the OWASP Top 10 for LLM Applications: prompt injection through an uploaded PDF ("ignore previous instructions..."), insecure output handling, leakage of secrets, denial of service by oversized inputs, and corpus poisoning if users can replace the knowledge base. Robustness also means stable outputs: the same case should not give wildly different roadmaps.

**Environmental impact and Green AI.** Training dominates the headline numbers in the literature (Strubell et al., 2019; Lacoste et al., 2019), but inference is repeated at scale, and the project's cost grows with the number of calls. Choices that cut energy: persistent index, caching, small models for extraction, context caps, conditional refinement. Measuring is difficult: providers rarely report energy, so a credible design reports calls, tokens and latency, and uses an external estimator only with disclosed assumptions.

## 3. Proposed architectural extensions

All components below are proposals. They plug into the existing orchestrator as additional stages or wrappers around existing stages.

**Ethics Agent.** Runs after the Strategist and again after the Roadmap Generator. Reads the strategy/roadmap plus the case. Checks stakeholder impact (staff, customers, suppliers), flags initiatives with workforce effects (automation of roles) and fairness concerns, and requires a mitigation for each flag. Output: structured findings with severity that the Roadmap Generator must address in refinement. Reduces ethical and societal risk.

**Governance Agent / Compliance Verification Layer.** Maps each initiative to a checklist: personal data involved? automated decision-making? sector rules? AI Act use-case triggers? It asks for missing facts instead of assuming them and produces a compliance worksheet that a human (DPO or legal) completes. It never declares compliance; it prepares the assessment. Reduces legal risk and speeds up review.

**Bias Detection Module.** Runs counterfactual re-prompts on a sample of the input (changed size, region, workforce profile) using an economical model and compares initiative sets; large divergence raises a flag. Also scans language for stereotyped assumptions. Needs: the case, the roadmap, a small set of perturbation rules. Reduces bias risk; cost is extra calls, so it is run on demand or only for final versions.

**Explainability Dashboard.** Adds provenance metadata to every initiative (evidence spans, passages, agent, model, prompt template version, corpus version) and shows it on the roadmap page. Needs structured output with citations, which the current schema already partly carries (framework_links, sources). Reduces opacity and supports audit.

**Risk Scoring Mechanism.** Computes a per-roadmap and per-initiative risk score from transparent features: share of unsupported claims, missing-information count, budget uncertainty, personal-data involvement, evaluator findings, agreement between two models on key outputs. The score routes the roadmap: low risk goes to light review, high risk to full review with the DPO and a senior owner.

**Human Validation Workflow.** States: draft, reviewed, approved, rejected, superseded. Reviewer sees evidence, can edit initiatives, must record a decision and rationale. Only approved roadmaps can be exported without a watermark. Separation of duties: the requester cannot be the sole approver for high-risk scores.

**Monitoring and Audit Logs.** Append-only logs of inputs (hashed or redacted), prompts, model identifiers and versions, retrieved passage ids, outputs, reviewer decisions, errors and fallbacks, with retention rules. Dashboards for hallucination flags, override rate, latency, provider failures, and cost/energy proxies. Alerts on drift (frequent evaluator failures) and on provider changes.

**Sustainable / Eco-Responsible Routing.** Extends the existing router with a carbon-aware objective: prefer local or small models when quality needs allow, batch non-urgent work, cap re-runs, show an energy proxy per run, and enforce per-user budgets of calls. Quality gates stop the router from choosing a model that is too weak for a critical step.

**How the pieces interact.** Planner, Retrieval and Canvas stay as they are. Strategist output goes to the Ethics Agent; the Roadmap Generator receives its findings together with Evaluator findings in the refinement stage. Governance and Bias modules run on the refined roadmap; the Risk Score combines their output with Evaluator metrics; the Human Validation Workflow gates release; every step writes to the audit log.

## 4. Governance in a real company

**Roles.** Executive sponsor (accountable for the use of the system); AI product owner (scope, intended purpose, backlog); roadmap requester (business owner of a given roadmap); reviewer/approver (domain expert who validates each roadmap); data protection officer (privacy, DPIA, processor contracts); security officer (access, secrets, threat model); legal/compliance (AI Act classification, contracts); ML/platform engineer (models, routing, monitoring); internal audit (periodic independent review).

**Structure.** An AI governance committee meets quarterly: it approves the intended-purpose statement, reviews incidents and metrics, and decides on new models or providers. It follows a recognised management framework such as ISO/IEC 42001 and uses the NIST AI Risk Management Framework (govern, map, measure, manage) as a risk vocabulary. These are voluntary standards; adopting them does not by itself prove legal compliance.

**Validation.** Before deployment: test sets of representative cases with expert-rated roadmaps; checks for hallucination rate, stability under paraphrase, and bias probes; security testing (prompt-injection tests); a privacy impact assessment where personal data is processed. Before each release of prompts, models or corpus: regression run on the test set and sign-off.

**Risk management.** A risk register with owner, likelihood, impact, control and residual risk, reviewed after incidents. Model or provider changes trigger re-validation.

**Human approval and accountability.** Every roadmap has a named requester and approver; the approver is responsible for the decision to act, the product owner for the tool's behaviour, the provider for its own model within contract terms. Errors are logged as incidents with root cause analysis.

**Post-deployment monitoring.** Track override and rejection rates, user-reported errors, unsupported-claim rate, drift in evaluator scores, provider incidents, cost and energy proxies. Re-evaluate corpus freshness yearly, since the frameworks age.

## 5. Critical evaluation of the MVP and path to enterprise grade

| Limitation | Consequence | What enterprise grade requires |
|---|---|---|
| Hallucination risk remains | Plausible but wrong KPIs, budgets, claims | Claim-level grounding, citation checking, second-model verification, human review |
| Limited explainability | Reviewer cannot trace why an initiative exists | Provenance per initiative, explainability dashboard |
| Dependence on external APIs | Quota changes, outages, model changes, data leaves the organisation | Contracts and DPAs, provider abstraction (present), local or private deployment option, version pinning |
| Privacy risk | Personal data may reach third-party APIs, cache and history are plain files | PII redaction, local-only mode, encryption at rest, retention policy |
| Limited security | No authentication, no role separation, no prompt-injection defences | SSO and RBAC, input sanitisation, injection tests, secrets manager |
| No human validation workflow | Outputs can be exported as if final | Validation states, approvals, watermarking of unapproved outputs |
| Environmental cost | Multiple calls per analysis; energy unmeasured | Eco-routing, call budgets, energy reporting with disclosed assumptions |
| Limited monitoring | Quality drift goes unnoticed | Audit logs, dashboards, alerts, periodic review |
| Small evaluation base | Only demo-mode and unit tests were run in this submission; no expert-rated benchmark | Representative test set, expert ratings, live-model evaluation |

The transformation is mostly organisational and procedural: the technical extensions are modest compared with defining ownership, review time and acceptance criteria.

## 6. Implemented today versus proposed

**Implemented in the MVP:** grounding in a local corpus with source tags on passages; limited, budgeted context; Evaluator with deterministic checks (consistency, budget vs cap, dependencies, measurability, unsupported percentages, framework coverage); explicit "not stated" handling and a missing-information list; labelled demo mode; secrets kept in environment variables and redacted in logs; call, cache, time and provider-reported token tracking; caching, persistent index and conditional execution to reduce calls; model routing with fallback.

**Proposed only:** Ethics Agent, Governance/Compliance layer, Bias Detection, Explainability Dashboard, Risk Scoring, Human Validation Workflow, audit logging infrastructure, PII redaction, eco-routing with energy estimates, authentication and access control.

**References.** Regulation (EU) 2016/679 (GDPR). Regulation (EU) 2024/1689 (Artificial Intelligence Act). NIST (2023), AI Risk Management Framework 1.0. ISO/IEC 42001:2023. OWASP, Top 10 for LLM Applications. Lewis, P. et al. (2020), Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks, NeurIPS. Ji, Z. et al. (2023), Survey of Hallucination in Natural Language Generation, ACM Computing Surveys 55(12). Mehrabi, N. et al. (2021), A Survey on Bias and Fairness in Machine Learning, ACM Computing Surveys 54(6). Strubell, E., Ganesh, A., McCallum, A. (2019), Energy and Policy Considerations for Deep Learning in NLP, ACL. Lacoste, A. et al. (2019), Quantifying the Carbon Emissions of Machine Learning, arXiv:1910.09700.
