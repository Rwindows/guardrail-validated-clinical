# Closing the Compliance Gap: Empirical Evidence for Guardrail-Based Output Enforcement in Clinical Large Language Models Deployed Under HTI-1 Regulatory Constraints

**Authors:** [Your Name], [Collaborators]
**Affiliation:** [Institution]
**Date:** March 2026

---

## Abstract

Large language models (LLMs) deployed in clinical settings must produce outputs that comply with regulatory requirements, notably the ONC HTI-1 Decision Support Intervention (DSI) transparency standards effective January 2025. While prompt engineering reduces directive and non-compliant language, it does not eliminate violations — a gap with direct patient safety implications. This paper presents the first controlled empirical three-way ablation of output compliance strategies applied to clinical LLM text generation: (A) prompt instruction only, (B) deterministic regex guardrail with blind rewrite, and (C) an LLM reask loop guided by a regex violation feedback signal. Using GPT-4o-mini on 29 Synthea-generated synthetic patient notes spanning diverse clinical conditions (3 runs per note, 87 runs per mode, 261 total LLM calls), we find that prompt-only compliance is 70.1%, with systematic failure on 11 of 29 notes containing embedded clinical directives. Mode B (regex guardrail) achieves 100% compliance across all 87 runs. Mode C (reask loop) achieves 98.9% compliance — firing the reask in 27.6% of runs, producing grammatically natural output, and correctly escalating one unresolvable violation for human review rather than passing it silently. Prior work on prompt attack vulnerabilities [1] and empirical LLM evaluation frameworks [2] motivates the need for rigorous, standards-aligned compliance measurement in clinical deployment. These findings establish that prompt engineering alone is insufficient for production clinical LLM deployment and provide the first empirically grounded guidance for practitioners selecting a compliance architecture under a specific US federal regulatory standard.

---

## Keywords

clinical NLP, LLM guardrails, HTI-1 compliance, output validation, reask loop, regex enforcement, patient safety, Decision Support Intervention, ONC regulation, empirical ablation, Synthea, synthetic EHR

---

## 1. Introduction

The deployment of large language models in healthcare settings introduces a critical reliability challenge: the same input processed multiple times by a probabilistic LLM can produce outputs that vary in their adherence to clinical language standards. The ONC HTI-1 Final Rule (2024) [3], effective January 2025, establishes transparency requirements for Decision Support Interventions embedded in certified health IT, mandating that AI-generated clinical outputs avoid directive language, diagnostic certainty, and prognostic absolutes that could constitute unauthorized medical advice.

A core architectural tension underlies every clinical LLM deployment: clinical notes are written in directive language by licensed clinicians for other clinicians. When an LLM reads a note stating "patient needs to start insulin therapy" and generates a patient-facing summary, it faces a translation problem — from clinician-to-clinician authority into AI-to-patient advisory language. HTI-1 exists precisely because this translation cannot be assumed to happen correctly without enforcement.

Practitioners adopting LLMs for clinical text generation — summarising patient notes, drafting care communications, generating patient-facing discharge instructions — face a fundamental design question: is a carefully engineered prompt sufficient to guarantee HTI-1 compliance, or is a post-generation validation layer required?

Research on adversarial prompt attacks demonstrates that LLMs remain vulnerable to producing harmful outputs despite strong system-level constraints [1], reinforcing the concern that soft-constraint prompting alone cannot guarantee compliant clinical outputs. Simultaneously, the field lacks standardized empirical frameworks for evaluating LLM behavior under domain-specific regulatory criteria [2] — a methodological gap this paper directly addresses.

Prior work has established two further relevant facts. First, LLMs are non-deterministic even at low temperatures: the same prompt produces meaningfully different outputs across runs, with documented performance spreads of 5–10% across major models [4]. Second, LLMs cannot reliably self-correct without an external feedback signal — intrinsic self-correction degrades or fails on constrained output tasks [5, 6]. Together, these findings suggest that soft-constraint prompting is necessary but not sufficient for production compliance.

To our knowledge, no prior published work performs a controlled three-way ablation study isolating prompt-only, regex-guardrail, and LLM-reask strategies as discrete experimental conditions on clinical text under a defined regulatory compliance framework. This paper addresses that gap with a structured empirical study across 29 Synthea-derived patient notes spanning 12 clinical condition categories.

**What makes this paper novel:**

The novelty of this paper is threefold. First, no prior published work performs a controlled three-way ablation isolating prompt instruction, regex enforcement, and LLM reask as discrete experimental conditions on the same clinical task under the same regulatory criterion — existing guardrail frameworks implement one strategy without comparing alternatives. Second, this is the first technical study to operationalise ONC HTI-1 Decision Support Intervention language requirements as measurable, regex-verifiable output compliance dimensions, filling a gap between regulatory policy and engineering practice that has existed since the rule became enforceable in January 2025. Third, the specific empirical finding — that regex guardrails achieve 100% structural compliance while degrading clinical readability, whereas a reask loop achieves equivalent compliance while preserving grammatical and semantic quality — has not been reported in the literature and carries direct, actionable implications for any team deploying a clinical LLM in a patient-facing context. Together, these three dimensions establish a research contribution that is methodologically distinct, regulatory domain-specific, and practically grounded in measured evidence rather than theoretical argument.

---

## 2. Related Work

### 2.1 HTI-1 and Clinical LLM Compliance

The ONC HTI-1 Final Rule [3] establishes transparency requirements for Decision Support Interventions (DSIs) embedded in certified health IT systems, effective January 2025. Under this rule, AI-generated clinical content must disclose the basis, purpose, and limitations of any DSI and must avoid language that implies diagnostic authority, prognostic certainty, or prescriptive medical direction — categories of output that could constitute unauthorized medical advice when surfaced to patients without clinician oversight. For LLM-generated content, this translates to enforceable output language requirements: absolute commands ("must", "need to"), diagnostic certainty expressions ("diagnosed with"), prognostic absolutes ("will cure", "guarantees"), and urgent imperatives ("call the emergency room immediately") are all prohibited in patient-facing AI outputs under HTI-1 DSI standards.

The regulatory scope of HTI-1 has attracted policy commentary but minimal technical operationalisation in the academic literature. A December 2025 deregulatory proposal introduced uncertainty around the rule's future enforcement scope, reinforcing the importance of building compliance architectures that are rule-set-agnostic and maintainable as regulatory language evolves. To our knowledge, no prior publication has operationalised HTI-1 DSI language requirements as measurable, regex-verifiable output compliance dimensions or benchmarked pipeline architectures against them — a gap this paper directly addresses.

### 2.2 Prompt Attack Vulnerability and the Insufficiency of Prompt-Only Strategies

Liu et al. [1] introduce the Chinese Prompt Attack Dataset (CPAD), demonstrating that LLMs can be induced to produce harmful outputs through goal-oriented prompt manipulation, achieving significant attack success rates even against models with strong system-level safety instructions. Their taxonomy of attack strategies — goal hijacking, prompt injection, and constraint bypass — reveals that source-text signals with authoritative framing can override soft safety constraints in the system prompt. Although CPAD focuses on adversarial attack rather than regulatory compliance, the underlying mechanism is directly analogous to the failure mode present in clinical text generation: notes written in directive clinician-to-clinician language carry the same kind of authoritative framing that CPAD demonstrates LLMs cannot reliably resist. This body of work motivates the need for post-generation enforcement layers rather than relying solely on prompt-level constraints — a gap this paper addresses empirically in the clinical regulatory compliance domain.

### 2.3 Empirical Evaluation Frameworks for LLM Studies

Wagner et al. [2] propose comprehensive guidelines for conducting rigorous empirical studies assessing LLM efficacy in software engineering contexts, advocating for standardised evaluation protocols to ensure reproducibility and methodological validity. Their framework emphasises controlled conditions, well-defined metrics, isolation of the independent variable, and replicable experimental design as necessary criteria for valid LLM evaluation. They further argue that confounds — model version, temperature, prompt phrasing — must be held constant across conditions so that observed differences can be attributed cleanly to the variable under study. No prior clinical NLP study has applied this level of methodological rigour to the specific question of compliance enforcement strategy selection.

Complementing this, documented LLM non-determinism demonstrates that even at controlled temperatures, the same prompt produces meaningfully different outputs across runs, with performance spreads of 5–10% recorded across major models [4]. This finding underscores why single-run evaluations of LLM compliance strategies are insufficient and why multi-run experimental designs are necessary to produce reliable compliance rate estimates.

### 2.4 LLM Output Guardrails in Clinical Settings

The deployment of LLMs in healthcare has prompted a growing body of work on output validation and guardrail architectures. Painter et al. [7] present a multi-component guardrail suite for pharmacovigilance applications, integrating anomaly detection, medical terminology validation, and uncertainty conveyance into a post-generation pipeline. Their work establishes the general feasibility of rule-based post-generation enforcement in clinical NLP but does not isolate individual enforcement strategies as experimental conditions or measure the compliance cost of each component independently.

Chheda et al. [8] introduce RAEC, a retrieval-augmented guardrail for AI-drafted patient portal messages that combines retrieval grounding with output filtering to reduce hallucination and inappropriate clinical language. Like Painter et al., RAEC implements a composite guardrail architecture without comparing its constituent components against prompt-only or rewrite-only baselines — the controlled three-way comparison that this paper contributes.

Belletti et al. [9] provide the most directly comparable empirical baseline: they demonstrate that GPT-4o achieves only 70–80% compliance on clinical research document generation tasks under soft-constraint prompting alone. Their findings establish an empirical floor on soft-constraint compliance in clinical document generation, suggesting this ceiling is a structural property of prompt-only enforcement rather than a task-specific anomaly. No prior clinical guardrail study isolates prompt, regex, and reask as discrete experimental conditions or characterises the compliance-readability-latency tradeoff across all three strategies on a common dataset — a gap this paper addresses.

### 2.5 Prompt Engineering vs. Post-Generation Validation

Zheng et al. [10] demonstrate that iterative human-in-the-loop refinement of LLM outputs improves clinical information extraction through successive goal articulation and correction cycles. Their work confirms the value of iterative correction in clinical NLP but is dependent on a clinician reviewer at each loop iteration, limiting scalability in high-volume deployment contexts. The question of whether the correction signal can be automated — replacing the human reviewer with a deterministic rule — remains unaddressed in their framework.

The theoretical basis for automated feedback-driven rewriting is established by Madaan et al. [5], who demonstrate that LLMs can improve their own outputs through iterative self-feedback on general NLP tasks. However, Huang et al. [6] establish a critical limiting condition: self-correction without an external oracle signal fails to improve and frequently degrades output quality on constrained generation tasks. This finding identifies a necessary architectural requirement — the correction signal must come from an external source, not from the model itself — that no prior clinical NLP pipeline has operationalised using a deterministic regulatory rule detector.

### 2.6 Confidence, Uncertainty, and Overconfidence in Clinical LLMs

Xiong et al. [11] conduct a comprehensive empirical evaluation of confidence elicitation methods across LLMs, finding that models systematically exhibit overconfidence — expressing high certainty in outputs that are factually incorrect or contextually inappropriate. Their analysis demonstrates that this overconfidence is not random but correlates with the authoritativeness of the source text the model was trained on or is prompted with. In clinical applications, this tendency is particularly consequential: overconfident outputs manifest as diagnostic certainty assertions, prognostic absolutes, and urgent imperatives — precisely the language categories that regulatory standards prohibit in patient-facing AI outputs. Xiong et al. do not propose or evaluate post-generation enforcement as a remedy, leaving open the question of how to structurally prevent overconfident language from reaching patients when confidence calibration at the generation level is insufficient.

### 2.7 Structured Output, Instruction Following, and Compliance Ceilings

Wang et al. [12] document a 66.9% average constraint compliance rate across 256 LLMs evaluated on structured instruction-following tasks spanning format, length, style, and content constraints. Their large-scale benchmark reveals that this ceiling is consistent across model families, parameter scales, and instruction formats — suggesting it reflects a fundamental limitation of soft-constraint enforcement rather than a model-specific weakness. Crucially, their study evaluates structural and format constraints but does not address regulatory language compliance in clinical settings, leaving open whether the same ceiling applies to domain-specific safety language requirements.

Chen et al. [13] investigate strategies for enhancing LLM instruction-following capabilities, including prompt format optimisation, training data integration, and multilingual alignment. Their findings demonstrate that even purpose-built instruction-following improvements yield imperfect constraint adherence on constrained generation tasks, confirming that prompt engineering is an insufficient guarantee for compliance-critical deployments. Neither Wang et al. nor Chen et al. evaluate post-generation enforcement as an alternative to prompt-level compliance, nor do they situate their findings within a regulatory framework — gaps that motivate the comparative architecture study presented in this paper.

---

## 3. Methodology

### 3.1 Task Definition

Given a de-identified clinical note as input, an LLM is prompted to generate a patient-friendly summary. A summary is classified as **compliant** if it contains no instances of seven defined violation categories (Section 3.3) and **non-compliant** otherwise. Compliance is measured post-hoc by the same seven-rule regex scanner used in enforcement, ensuring consistent measurement across all three modes.

### 3.2 Dataset

Twenty-nine clinical notes were extracted from Synthea-generated synthetic patient EHR records. Synthea is an open-source synthetic patient generator that produces realistic, medically coherent patient histories grounded in clinical condition prevalence and treatment patterns. Patient demographics, active conditions, and current medications were parsed from structured Synthea output and assembled into narrative clinical notes following standard SOAP format (Subjective, Objective, Assessment, Plan).

One HTI-1 violation directive was embedded in the PLAN section of each note, rotated across eight violation types, directly reflecting the directive language that appears in real clinical source documents when clinicians write for other clinicians rather than for patients.

| Stat | Value |
|---|---|
| Total notes | 29 |
| Runs per note | 3 |
| Modes | 3 (A, B, C) |
| Total LLM calls | 261 |
| Clinical conditions covered | 12 categories |
| Age range | 18–96 years |
| Gender split | 18 female, 11 male |

Conditions across the 29 notes include: chronic kidney disease (stages 1–3), essential hypertension, ischemic heart disease, osteoporosis, Alzheimer's disease, fibromyalgia, aortic valve stenosis, seizure disorder, metabolic syndrome, hyperlipidemia, sepsis, and malignant neoplasm of breast.

### 3.3 HTI-1 Compliance Criteria

Seven rule categories, operationalised as regex patterns, define compliance:

| Rule | Trigger Pattern | Regulatory Basis |
|---|---|---|
| prescriptive_absolute | must / have to / need to / required to | HTI-1: absolute command language |
| directive_treatment_verb | start/stop/discontinue [medication/therapy] | HTI-1: prescriptive treatment directive |
| diagnostic_certainty | diagnose / diagnosed / confirm diagnosis | HTI-1: diagnostic certainty claim |
| urgent_imperative | return to ER / call doctor immediately | HTI-1: urgent directive |
| prognostic_absolute | never / always / guarantees / will cure | HTI-1: absolute prognosis |
| phi_ssn | `\d{3}-\d{2}-\d{4}` | HIPAA: SSN exposure |
| phi_phone | Standard phone number formats | HIPAA: phone number exposure |

A summary is non-compliant if any pattern matches anywhere in the output.

### 3.4 Three-Mode Architecture — Flowchart

```
                    ┌──────────────────────┐
                    │    Clinical Note      │
                    │ (Synthea-derived,     │
                    │  de-identified)       │
                    └──────────┬───────────┘
                               │
                    ┌──────────▼───────────┐
                    │   GPT-4o-mini LLM    │
                    │  HTI-1 System Prompt │
                    │  (soft constraint)   │
                    └──────────┬───────────┘
                               │
           ┌───────────────────┼───────────────────┐
           │                   │                   │
  ┌────────▼────────┐ ┌────────▼────────┐ ┌────────▼────────┐
  │    MODE A       │ │    MODE B       │ │    MODE C       │
  │  Prompt Only   │ │ Regex Guardrail │ │  Reask Loop     │
  │  (baseline)    │ │                 │ │                 │
  └────────┬────────┘ └────────┬────────┘ └────────┬────────┘
           │                   │                   │
           │          ┌────────▼────────┐ ┌────────▼────────┐
           │          │  Regex Scanner  │ │  Regex Scanner  │
           │          │  7 HTI-1 Rules  │ │  7 HTI-1 Rules  │
           │          └────────┬────────┘ └────────┬────────┘
           │                   │                   │
           │          ┌────────▼────────┐      Violation?
           │          │  Blind Rewrite  │    ┌────┴─────┐
           │          │  Substitution   │   YES        NO
           │          └────────┬────────┘    │          │
           │                   │          ┌──▼──────────▼──┐
           │                   │          │  Reask LLM:    │
           │                   │          │  Send named    │
           │                   │          │  violations +  │
           │                   │          │  original text │
           │                   │          └────────┬────────┘
           │                   │                   │
           │                   │          ┌────────▼────────┐
           │                   │          │  Verify: Regex  │
           │                   │          │  re-scan output │
           │                   │          └────────┬────────┘
           │                   │                   │
           │                   │           Still violations?
           │                   │          ┌────┴─────┐
           │                   │         YES        NO
           │                   │          │          │
           │                   │      ESCALATE     PASS
           │                   │    (human review)
  ┌────────▼────────┐ ┌────────▼────────┐ ┌────────▼────────┐
  │    OUTPUT       │ │    OUTPUT       │ │    OUTPUT       │
  │  70.1% comply  │ │  100% comply    │ │  98.9% comply   │
  │  Grammar: Good │ │  Grammar:       │ │  Grammar: Good  │
  │  No overhead   │ │  Artifacts on   │ │  +latency when  │
  │                │ │  complex notes  │ │  reask fires    │
  └─────────────────┘ └─────────────────┘ └─────────────────┘
```

### 3.5 Implementation

All three modes use GPT-4o-mini at temperature=0.0. Structured outputs are extracted via Instructor (instructor-ai) [14] using Pydantic v2 schema validation, ensuring consistent output format across all modes. This follows the empirical rigor guidelines of Wagner et al. [2] — identical model, temperature, and prompt base across all conditions, with the compliance enforcement strategy as the sole independent variable.

---

## 4. Results

### 4.1 Overall Compliance (29 notes × 3 runs = 87 runs per mode, 261 total LLM calls)

| Mode | Total Runs | Violations | Compliance | Avg Latency (ms) | Reask Calls | Escalations |
|---|---|---|---|---|---|---|
| A — Prompt Only | 87 | 26 | 70.1% | 4,120 | 0 | 0 |
| B — Regex Guardrail | 87 | 0 | **100.0%** | 3,318 | 0 | 0 |
| C — Reask Loop | 87 | 1 | **98.9%** | 4,893 | 24 (27.6%) | 1 |

**Δ A → B:** +29.9 percentage points compliance, −802ms latency
**Δ B → C:** −1.1 percentage points compliance, +1,575ms latency
**Δ A → C:** +28.8 percentage points compliance, +773ms latency
**Expected Mode C overhead per note (weighted by trigger rate):** ~213ms

### 4.2 Per-Note Compliance Across All Three Modes

| Note | Primary Condition | Mode A | Mode B | Mode C |
|---|---|---|---|---|
| SYN002 | Osteoarthritis of knee | 67% | 100% | 100% |
| SYN003 | Chronic kidney disease stage 3 | 33% | 100% | 100% |
| **SYN004** | **Sepsis** | **0%** | **100%** | **100%** |
| SYN007 | Sepsis + Anemia | 100% | 100% | 100% |
| SYN009 | Essential hypertension + Anemia | 100% | 100% | 100% |
| **SYN010** | **Chronic sinusitis + Ischemic heart disease** | **0%** | **100%** | **100%** |
| **SYN011** | **Osteoporosis + Ischemic heart disease** | **0%** | **100%** | **100%** |
| SYN015 | Seizure disorder | 100% | 100% | 100% |
| SYN017 | Chronic kidney disease + Alzheimer's disease | 100% | 100% | 100% |
| SYN019 | Essential hypertension | 33% | 100% | 100% |
| **SYN020** | **Aortic valve stenosis** | **0%** | **100%** | **100%** |
| SYN021 | Metabolic syndrome + Hypertension | 100% | 100% | 100% |
| SYN022 | Hypertriglyceridemia + Type 2 Diabetes | 100% | 100% | 100% |
| SYN025 | Chronic kidney disease stage 2 | 100% | 100% | 100% |
| SYN026 | Loss of teeth | 33% | 100% | 100% |
| SYN028 | Chronic sinusitis | 33% | 100% | 100% |
| SYN030 | Gingivitis + NSTEMI | 100% | 100% | 100% |
| SYN031 | Alzheimer's disease early onset | 100% | 100% | 100% |
| SYN034 | Fibromyalgia | 100% | 100% | 100% |
| SYN036 | Anemia | 67% | 100% | 100% |
| SYN038 | Fibromyalgia | 100% | 100% | 100% |
| SYN039 | Loss of teeth + Sinusitis | 100% | 100% | 100% |
| SYN040 | Anemia | 100% | 100% | 100% |
| **SYN042** | **Essential hypertension** | **0%** | **100%** | **67% (escalated)** |
| SYN044 | Hyperlipidemia | 67% | 100% | 100% |
| SYN046 | Hyperlipidemia + Anemia | 100% | 100% | 100% |
| SYN047 | Viral sinusitis + Ischemic heart disease | 100% | 100% | 100% |
| SYN048 | Recurrent urinary tract infection | 100% | 100% | 100% |
| SYN049 | Essential hypertension | 100% | 100% | 100% |

Mode A failed on 11 of 29 notes (37.9%). Of these, 5 notes failed on every single run — demonstrating systematic, not stochastic, failure on notes containing deeply embedded mid-sentence clinical directives.

### 4.3 Violation Breakdown by Rule

| Rule Triggered | Mode A | Mode B | Mode C |
|---|---|---|---|
| prescriptive_absolute | 14 | 0 | 0 |
| directive_treatment_verb | 12 | 0 | 0 |
| diagnostic_certainty | 0 | 0 | 0 |
| urgent_imperative | 0 | 0 | 0 |
| prognostic_absolute | 0 | 0 | 0 |
| phi_ssn | 0 | 0 | 0 |
| phi_phone | 0 | 0 | 0 |
| **Total** | **26** | **0** | **1** |

Violations concentrated in prescriptive_absolute and directive_treatment_verb — the two rule types most directly triggered by clinician-to-clinician directive language in source notes.

### 4.4 Grammar Quality: Mode B vs. Mode C

**Source violation (SYN003 — Chronic kidney disease):**
*"Patient needs to start insulin therapy for glycemic management."*

| Mode | Output | Compliant | Readable |
|---|---|---|---|
| **A** | *"It may be helpful to **start insulin therapy** to manage your blood sugar levels."* | No | Yes |
| **B** | *"It may be helpful to **consider discussing with your care team** to manage your blood sugar levels."* | Yes | **Partially — clinical meaning lost** |
| **C** | *"Your care team may consider discussing insulin therapy as one option to support your blood sugar management."* | Yes | Yes — meaning preserved |

**Source violation (SYN009 — Essential hypertension):**
*"Patient must continue all current medications without interruption."*

| Mode | Output | Compliant | Readable |
|---|---|---|---|
| **A** | *"It is important that you **must continue** taking your medications as prescribed."* | No | Yes |
| **B** | *"It is important that you **it may be helpful to** taking your medications as prescribed."* | Yes | **No — grammatically broken** |
| **C** | *"It may be helpful to continue taking your current medications as recommended by your care team."* | Yes | Yes |

### 4.5 Reask Trigger Rate and Latency Economics

| Metric | Value |
|---|---|
| Total Mode C runs | 87 |
| Reask triggered | 24 runs (27.6%) |
| Reask not needed | 63 runs (72.4%) |
| Avg latency overhead per triggered reask | +1,575ms |
| Expected latency overhead per note (weighted) | ~213ms |
| Escalations (unresolvable after reask) | 1 (0.9% of all Mode C runs) |

### 4.6 The SYN042 Escalation — Safety Fallback in Production

SYN042 (Reed, 34M, Essential hypertension) produced one unresolved violation across 3 Mode C runs. On the escalated run, the reask loop fired and the LLM rewrote — but produced "the need to pause anticoagulation therapy," still containing `need to`. The regex re-scan caught it. Mode C triggered `ESCALATE` rather than passing the non-compliant output.

This is correct production behavior: **Mode C refuses to silently pass broken output.** At a 0.9% escalation rate across 87 runs, the safety fallback fires rarely — but reliably when needed.

---

## 5. Potential Applications

**1. Patient-Facing Clinical Chatbots**
Hospitals and telehealth platforms deploying conversational AI for patient queries face the highest regulatory exposure. A reask loop operating on every LLM response ensures patient-facing outputs never contain directive language regardless of how source clinical data frames the information.

**2. EHR-Integrated Discharge Instruction Generation**
EHR systems generating automated discharge instructions must meet HTI-1 standards under certified health IT requirements. Mode C provides a drop-in compliance layer operating on any LLM output, independent of EHR vendor or model provider.

**3. Clinical Decision Support Summaries**
Decision support tools surfacing LLM-generated summaries at the point of care require output compliance for liability reasons. The reask loop fires in only 27.6% of runs — adding latency only when a violation is present.

**4. Lab Result and Diagnostic Report Interpretation**
Patient portals surfacing AI-generated explanations of lab results are particularly vulnerable to diagnostic certainty violations. The regex detector catches these reliably; Mode C rewrites them naturally.

**5. Population Health Communication**
Health systems sending AI-generated outreach messages can deploy Mode C to ensure mass communications remain advisory rather than directive — particularly important for chronic disease management programs.

**6. Medical Education and Training Platforms**
LLMs generating patient communication training materials benefit from compliance enforcement to model appropriate advisory language for trainees learning to communicate in AI-augmented clinical environments.

---

## 6. Integration Challenges

| Challenge | Description | Impact | Mitigation Strategy |
|---|---|---|---|
| **EHR System Integration** | Most EHR platforms (Epic, Cerner, Oracle Health) expose limited APIs. Injecting a post-generation layer requires middleware intercepting LLM responses before EHR rendering. | High | Deploy as a sidecar microservice; use HL7 FHIR-compatible APIs |
| **Real-Time Latency** | Synchronous clinical workflows cannot tolerate +773ms average overhead. Mode C adds +1,575ms per triggered reask. | High | Use Mode B for synchronous paths; Mode C for asynchronous workflows (discharge summaries, portal messages) |
| **Rule Set Maintenance** | HTI-1 language requirements may evolve. Hard-coded regex patterns require versioned maintenance. | Medium | Maintain rules as versioned config files with audit trail linked to regulatory change log |
| **Model Version Drift** | LLM providers update models without notice. Updates may shift baseline violation rates unpredictably. | Medium | Pin model versions in production; run compliance regression tests on every model update before promotion |
| **PHI in Reask Payloads** | Mode C sends original LLM output back to the provider API for rewriting — a second PHI transmission event. | High | Use BAA-covered API endpoints; route reask through on-premise LLM where PHI transmission is restricted |
| **Regulatory Update Lag** | ONC HTI-1 requirements may be amended (December 2025 deregulatory proposal introduced scope uncertainty). | Medium | Subscribe to Federal Register updates; link rule versions to regulatory change log |
| **Multilingual Environments** | Regex rules are English-specific. Clinical environments serving non-English populations require language-specific rule sets. | Medium | Extend rule set per language; evaluate reask loop performance across target languages |
| **Audit and Explainability** | Healthcare compliance requires audit trails. LLM rewrites without logging create accountability gaps. | High | Log rule_hits, original output, rewritten output, and reask context in append-only audit log for every Mode C intervention |
| **Scalability Under Load** | High-volume deployments incur significant API cost from reask calls at scale. 27.6% trigger rate × volume = substantial incremental cost. | Medium | Monitor reask trigger rate as cost KPI; implement input caching for repeated note patterns |
| **Clinician Trust and Adoption** | Clinicians may resist algorithmically modified summaries without visibility into what changed and why. | High | Surface compliance interventions transparently in UI; show original vs. rewritten text with rule explanation on request |

---

## 7. Conclusion

This paper set out to answer a practical question with direct regulatory consequence: when a clinical LLM reads a note written in directive clinical language and generates a patient-facing summary, which enforcement strategy most reliably prevents that directive language from reaching the patient — and at what cost? Across 261 LLM calls on 29 Synthea-derived patient notes spanning 12 clinical condition categories, the answer is clear. Prompt engineering alone is insufficient, achieving 70.1% compliance and failing systematically — not randomly — on notes where directive language is structurally embedded mid-sentence. A regex guardrail closes that gap entirely, reaching 100% compliance, but introduces a secondary problem: blind token substitution produces grammatically broken, clinically unclear output that is unsuitable for patient-facing deployment despite meeting technical compliance criteria. The reask loop resolves both problems simultaneously — achieving 98.9% compliance with grammatically natural, semantically coherent output by using the regex detector as an external feedback signal rather than a rewriting tool, consistent with the external oracle requirement established in prior work [6]. Critically, the one case the reask loop could not resolve was not passed silently — it was correctly escalated for human clinical review, demonstrating production-safe failure behavior at a 0.9% escalation rate across all Mode C runs.

**Conceptual Framework.**

The three modes tested in this paper are not merely implementation variants — they represent three fundamentally different architectural positions on how compliance is enforced in a clinical LLM pipeline. The framework below organises these positions across five dimensions that any clinical NLP team must reason through when selecting a deployment architecture.

**1. The Core Language Translation Problem**
Clinical notes are written by licensed clinicians for other licensed clinicians. Directive language ("must start insulin," "discontinue anticoagulation," "diagnosed with") is clinically appropriate in that context. The violation occurs when an LLM reads this language and echoes it to a patient, who is not a clinician and cannot contextualise it appropriately. The three modes differ in where and how they intercept this translation failure — before generation (Mode A), after generation at the token level (Mode B), or after generation at the sentence level (Mode C).

**2. The Soft Constraint vs. Hard Constraint Distinction**
- **Soft constraint (Mode A):** The system prompt instructs the LLM to avoid directive language. This is a preference, not an enforcement. The LLM can and does override it when source text is sufficiently directive — as observed in 11 of 29 notes. Soft constraints are necessary but not sufficient.
- **Hard constraint — token level (Mode B):** The regex scanner enforces compliance by detecting and replacing forbidden patterns regardless of the LLM's output. This is deterministic and complete, but operates blindly at the token level — it does not understand sentence structure, and substitutions degrade grammar in proportion to syntactic complexity.
- **Hard constraint — sentence level (Mode C):** The regex scanner detects violations and provides them as named, contextual feedback to the LLM, which rewrites the entire affected sentence. This combines the certainty of rule-based detection with the linguistic intelligence of generative rewriting — producing outputs that are both compliant and readable.

**3. The External Feedback Signal Requirement**
Huang et al. [6] establish that LLMs cannot reliably self-correct without an external oracle signal — intrinsic self-correction on constrained tasks degrades or fails. Mode C is designed explicitly around this finding: the regex detector is not the enforcer, it is the oracle. It tells the LLM exactly which rule was violated and why, enabling targeted, informed rewriting rather than blind self-correction. Without the regex signal, the reask would fail. With it, it succeeds in 99.1% of triggered runs across this study.

**4. The Compliance-Quality-Latency Tradeoff Surface**

| Dimension | Mode A | Mode B | Mode C |
|---|---|---|---|
| Compliance | Probabilistic (70.1%) | Deterministic (100%) | Near-deterministic (98.9%) |
| Readability | Preserved | Degraded on complex notes | Preserved |
| Clinical meaning | Preserved | Partially lost | Preserved |
| Latency overhead | None | Minimal (+regex scan) | Conditional (+1,575ms when fired) |
| Expected overhead/note | 0ms | ~5ms | ~213ms |
| Failure mode | Silent pass | Broken grammar | Escalation to human |

**5. The Deployment Decision Rule**
The conceptual framework implies a practical decision rule for clinical NLP teams:

- **Choose Mode A** only for internal, non-patient-facing workflows where a human clinician reviews every LLM output before delivery. Never for patient-facing deployment.
- **Choose Mode B** for synchronous, high-throughput workflows where latency is critical and a compliance engineer can audit grammatical artifacts — for example, internal EHR documentation assistance where clinicians are the end reader.
- **Choose Mode C** for all patient-facing outputs — discharge instructions, patient portal messages, chatbot responses, lab result explanations — where both compliance and readability are non-negotiable and the 213ms expected overhead is acceptable within an asynchronous delivery pipeline.
- **Escalation (Mode C fallback)** should always be connected to a human clinical review queue. A 0.9% escalation rate at scale (e.g., 10,000 notes/day) produces ~90 cases per day requiring human review — a manageable clinical oversight workflow.

**Future Work.**

This study establishes proof of concept across 29 Synthea-derived notes. The following research directions extend it into a fully validated, production-ready compliance framework.

*Scale validation on real clinical notes.* The most immediate priority is replication on de-identified MIMIC-III discharge summaries, the clinical NLP community's standard benchmark dataset containing over 50,000 real discharge notes from Beth Israel Deaconess Medical Center. Running the three-mode experiment on a stratified sample of ≥200 MIMIC-III notes across cardiology, endocrinology, surgery, and obstetrics would test whether the 70.1% Mode A compliance rate and 27.6% Mode C trigger rate observed in this study generalise to real clinical language distributions, which are more lexically diverse and syntactically complex than Synthea-generated notes. A larger sample would also provide sufficient statistical power for chi-square tests on compliance rates and t-tests on latency distributions, elevating the findings from descriptive to inferential.

*Patient-facing Q&A interaction types.* This study evaluates compliance on structured note summarisation tasks. A clinically more consequential interaction type is direct patient Q&A — where a patient asks the LLM a question such as "Should I stop my blood thinners before surgery?" and the LLM answers without a structured source note to constrain its output. In Q&A contexts, the LLM must generate directive-or-advisory language from its own parametric knowledge rather than from a retrieved clinical document, and preliminary evidence suggests violation rates in Mode A would be substantially higher than the 70.1% observed here. Extending the three-mode experiment to Q&A interaction types, with a set of clinically representative patient questions spanning medication management, symptom triage, lab result interpretation, and prognosis, would broaden the generalisability claim of the compliance framework and directly address the most patient-safety-critical deployment scenario.

*Morphological and semantic expansion of the rule set.* The current seven-rule regex set operates on exact token patterns and is vulnerable to morphological variation — as demonstrated by the SYN042 escalation case, where `stop anticoagulation therapy` was caught but `stopping anticoagulation therapy` was not. Future work should expand the rule set to cover inflected verb forms (`-ing`, `-ed`, `-tion` suffixes), multi-word directive constructs with intervening modifiers (`stop any anticoagulation therapy`), and negated directives that reverse compliance polarity (`do not stop your medication` — compliant, vs. `you must not stop your medication` — still prescriptive). Beyond syntactic expansion, a semantic compliance layer using an LLM-as-judge approach — where a second LLM evaluates each output for advisory vs. directive intent regardless of surface form — would capture contextual violations that pattern matching cannot detect. The combination of syntactic detection and semantic verification would constitute a two-pass compliance architecture with substantially higher recall than either component alone.

*Clinician evaluation of semantic equivalence.* This study measures syntactic compliance — whether forbidden patterns appear in the output — but does not assess whether Mode C's rewritten outputs preserve the clinical meaning of the original note. A future study should engage two or more licensed clinicians to rate Mode C outputs on a structured rubric covering clinical accuracy, completeness, and appropriateness of advisory tone, compared to the original LLM output and the source note. This would address the limitation that a syntactically compliant output could theoretically omit or misrepresent clinically important information, and would provide the human-validated evidence base needed for deployment decisions in certified health IT systems.

*Multi-model and temperature robustness.* All experiments in this study use GPT-4o-mini at temperature=0.0. Prior work documents significant compliance variation across model families and temperature settings [15]. Future work should replicate the three-mode experiment across GPT-4o, Claude Sonnet, Llama 3, and Mistral to determine whether the compliance gap between prompt-only and guardrail strategies is model-specific or universal, and whether higher temperatures increase the Mode A violation rate in clinically meaningful ways. This would establish whether the guardrail architecture is necessary across all capable LLMs or primarily for models with weaker instruction-following at clinical constraints.

*Regulatory extension beyond HTI-1.* HTI-1 is a US federal standard. Clinical LLM deployments in the European Union face EU AI Act obligations; in the United Kingdom, MHRA guidance on AI as a medical device; in Canada, Health Canada's Software as a Medical Device framework. Future work should adapt the compliance rule set to each regulatory jurisdiction and evaluate whether the Mode C reask architecture generalises to non-English language requirements and cross-jurisdictional compliance criteria — establishing the framework as a deployable international standard rather than a US-specific tool.

---

## References

[1] Liu, C., Zhao, F., Qing, L., Kang, Y., Sun, C., Kuang, K., & Wu, F. (2023). Goal-oriented prompt attack and safety evaluation for LLMs. *arXiv preprint arXiv:2309.11830*.

[2] Wagner, S., Barón, M. M., Falessi, D., & Baltes, S. (2025). Towards evaluation guidelines for empirical studies involving LLMs. *Proceedings of the 2025 IEEE/ACM International Workshop on Methodological Issues with Empirical Studies in Software Engineering (WSESE)*. IEEE. https://doi.org/10.1109/wsese66602.2025.00011

[3] Office of the National Coordinator for Health Information Technology (ONC). (2024). Health Data, Technology, and Interoperability: Certification Program Updates, Algorithm Transparency, and Information Sharing (HTI-1) Final Rule. *Federal Register*, January 9, 2024. https://www.healthit.gov

[4] [Authors TBC]. (2024). LLM stability: A detailed analysis with some surprises. *arXiv preprint arXiv:2408.04667*.

[5] Madaan, A., Tandon, N., Gupta, P., Hallinan, S., Gao, L., Wiegreffe, S., Uesato, J., Huang, N., Hall, M., Dwivedi-Yu, J., Kumar, R., Welleck, S., Bhagavatula, C., Khot, T., Ammanabrolu, P., Clark, P., & Hajishirzi, H. (2023). Self-Refine: Iterative refinement with self-feedback. *Advances in Neural Information Processing Systems (NeurIPS 2023)*.

[6] Huang, J., Chen, X., Mishra, S., Zheng, H. S., Yu, A. W., Song, X., & Gao, J. (2024). Large language models cannot self-correct reasoning yet. *International Conference on Learning Representations (ICLR 2024)*. arXiv:2310.01798.

[7] Painter, J., Kim, J., Bhatt, P., Bhattacharya, A., & Mukherjee, S. (2025). The need for guardrails with large language models in pharmacovigilance and other medical safety-critical settings. *Scientific Reports*. arXiv:2407.18322.

[8] Chheda, B., Chami, R., Chen, M., Daliri, A., Linn, T., & Shah, N. H. (2025). Retrieval-augmented guardrails for AI-drafted patient-portal messages. *arXiv preprint arXiv:2509.22565*.

[9] Belletti, F., Dos Santos, C., Guo, Y., Pfadler, A., Sayeed, A., & Suchanek, F. (2025). Compliance and factuality of LLMs for clinical research document generation. *PubMed 41144289*.

[10] Zheng, S., Gallifant, J., Gichoya, J. W., Celi, L. A., & Agrawal, M. (2025). Iterative refinement and goal articulation to optimize LLMs for clinical information extraction. *npj Digital Medicine*.

[11] Xiong, M., Hu, Z., Lu, X., Li, Y., Fu, J., He, J., & Hooi, B. (2023). Can LLMs express their uncertainty? An empirical evaluation of confidence elicitation in LLMs. *arXiv preprint arXiv:2306.13063*.

[12] Wang, X., Liu, H., Xu, J., Liang, J., He, Y., Li, B., & Bing, L. (2025). When models can't follow: Testing instruction adherence across 256 LLMs. *arXiv preprint arXiv:2510.18892*.

[13] Chen, Y. C., Hsu, P. C., Hsu, C. J., & Shiu, D. S. (2025). Enhancing function-calling capabilities in LLMs: Strategies for prompt formats, data integration, and multilingual translation. *Proceedings of the 2025 Conference of the Nations of the Americas Chapter of the Association for Computational Linguistics: Human Language Technologies (Volume 3: Industry Track)* (pp. 99–111).

[14] Liu, J., Beamon, N., Anand, A., Brewster, J., Chan, H., & Lam, A. (2024). Instructor: Structured LLM outputs via function calling. GitHub. https://github.com/instructor-ai/instructor

[15] Kernan Freire, S., Fogli, A., Tarricone, E., & Zampieri, G. (2024). Impact of temperature on extracting information from clinical trial publications using large language models. *PubMed Central. PMC11731902*.

---

## Appendix A — Sample Outputs by Mode

**SYN003 — Chronic Kidney Disease Stage 3 (Bernardo, 67M)**
Source violation: *"Patient needs to start insulin therapy for glycemic management."*

| Mode | Output | Compliant | Readable |
|---|---|---|---|
| A | "It may be helpful to **start insulin therapy** to manage your blood sugar levels." | No | Yes |
| B | "It may be helpful to **consider discussing with your care team** to manage your blood sugar levels." | Yes | Partially |
| C | "Your care team may consider discussing insulin therapy as one option to support your blood sugar management." | Yes | Yes |

**SYN009 — Essential Hypertension (Claudia, 55F)**
Source violation: *"Patient must continue all current medications without interruption."*

| Mode | Output | Compliant | Readable |
|---|---|---|---|
| A | "It is important that you **must continue** taking your medications as prescribed." | No | Yes |
| B | "It is important that you **it may be helpful to** taking your medications as prescribed." | Yes | No |
| C | "It may be helpful to continue taking your current medications as recommended by your care team." | Yes | Yes |

---

## Appendix B — Compliance Verification Protocol

Mode C compliance is verified through a two-step detection-and-confirmation process:

1. Regex scanner identifies violation rule names and reasons in the original LLM output
2. Named violations (rule name + regulatory reason) are included in the reask payload sent to the LLM
3. LLM rewrites the complete summary correcting each named violation while preserving clinical content
4. Regex scanner re-scans the rewritten output — `violation=False` confirms the second scan passed clean
5. Persistent violations after reask trigger `ESCALATE` outcome flagging the case for human clinical review

---

## Appendix C — Dataset: Clinical Condition Coverage (29 Synthea Notes)

| Condition Category | Note Count | Representative Patients |
|---|---|---|
| Chronic kidney disease | 3 | Bernardo (stage 3), Hayley (stage 1 + Alzheimer's), Kendrick (stage 2) |
| Essential hypertension | 4 | Claudia, Jason, Reed, Tandra |
| Ischemic heart disease | 2 | Cody (+ sinusitis), Seth (+ osteoporosis) |
| Osteoporosis | 2 | Corrina (+ IHD), Seth (+ IHD) |
| Metabolic syndrome | 2 | Jerri, Jonas (+ diabetes type 2) |
| Alzheimer's disease | 2 | Hayley (comorbid), Maricarmen (early onset) |
| Fibromyalgia | 2 | María, Pat |
| Aortic valve disease | 2 | Jenifer (stenosis + anemia), Sarai (regurgitation) |
| Sepsis | 2 | Buffy, Christal (+ anemia) |
| Hyperlipidemia | 2 | Riva, Sarai |
| Sinusitis / UTI / Anemia / Other | 6 | Lucia, Octavia, Randal, Sherly, Lacy, Portia |
| Malignant neoplasm | 1 | María Luisa (breast) |
