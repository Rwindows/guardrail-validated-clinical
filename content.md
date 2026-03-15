# Prompt, Guard, Re-Ask: Empirical Evaluation of Three Output Compliance Strategies for Clinical LLMs Under HTI-1

## Research Summary

This project empirically compares three distinct strategies for ensuring clinical LLM outputs comply with HTI-1 Decision Support Intervention requirements. Using GPT-4o-mini on de-identified clinical notes, we isolate and measure each strategy as a discrete experimental condition — a controlled comparison absent from the existing literature.

---

## The Three Modes

| Mode | Strategy | How it works |
|---|---|---|
| A | Prompt Only | Strong system prompt instructs LLM to avoid directive language. No post-generation check. |
| B | Regex Guardrail | Post-generation regex scans and blindly rewrites violations. Fast, deterministic. |
| C | Reask Loop | Regex detects violations, sends flagged text + violation context back to LLM for proper rewrite. |

---

## Core Results (6 notes × 5 runs = 30 runs per mode)

| Mode | Violations | Compliance | Avg Latency | Grammar Quality |
|---|---|---|---|---|
| A — Prompt Only | 10/30 | 66.7% | 3,461ms | Good |
| B — Regex Guardrail | 0/30 | 100% | 3,558ms | Broken on directive notes |
| C — Reask Loop | 0/30 | 100% | 4,027ms | Good |

**Key finding:** Prompt alone fails 33.3% of the time on clinically directive notes. Both B and C achieve 100% compliance. Mode C additionally preserves readability at a cost of +469ms per reask call.

---

## Research Phases

1. **Project Setup** — structure, config, three-mode pipeline
2. **Data** — 6 synthetic de-identified clinical notes covering diabetes, NSTEMI, hypercholesterolaemia, post-surgical discharge, gestational diabetes, COPD
3. **Experiment** — 5 runs × 6 notes × 3 modes = 90 total LLM calls
4. **Evaluation** — compliance rate, violation breakdown, grammar quality, latency per mode
5. **Research Paper** — manuscript in `paper/`

---

## Why This Is Novel

No existing published paper performs a controlled three-way ablation (A vs B vs C) on clinical text under HTI-1 criteria. The reask loop has never been academically evaluated in clinical NLP. This paper gives it its first empirical treatment.

Theoretical grounding: Huang et al. (ICLR 2024) — LLMs cannot self-correct without an external feedback signal. The regex detector provides exactly that signal, enabling the reask to work reliably.

---

## Directory Structure

```
guardrail-validated-clinical/
├── data/
│   ├── raw/                  # Drop real de-identified notes here
│   └── sample_notes.csv      # 6 synthetic notes
├── guardrails/
│   └── clinical_rules.rail   # HTI-1 rule pack (XML)
├── src/
│   ├── schemas.py            # Pydantic: ClinicalSummary, RewrittenSummary, ValidationResult
│   ├── prompt.py             # System prompt
│   ├── llm_wrapper.py        # generate() + reask() via Instructor
│   ├── validator.py          # Mode A / B / C validators
│   ├── run_pipeline.py       # CLI — --mode A|B|C --runs N
│   └── evaluate.py           # Three-way comparison table
├── results/
│   ├── mode_A.csv
│   ├── mode_B.csv
│   ├── mode_C.csv
│   └── eval_metrics.json
├── paper/
│   └── paper.md              # Research manuscript
├── cloud.md
└── pyproject.toml
```

---

## Status

- [x] Phase 1: Project structure
- [x] Phase 2: Sample data created
- [x] Phase 3: Three-mode pipeline implemented and validated
- [x] Phase 4: Metrics computed — eval_metrics.json
- [ ] Phase 5: Research paper — in progress
