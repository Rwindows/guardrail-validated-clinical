# Guardrail-Validated Clinical LLM Summaries

Converts raw clinical notes into **HTI-1–compliant, patient-friendly summaries** by pairing GPT-4o-mini with a deterministic guardrail layer.

- **Soft-constraint** — Prompt asks the LLM to avoid directive language
- **Hard-constraint** — Guardrail rewrites or blocks violations post-generation
- **Retry budget** — One automatic safe-completion retry; persistent failures → human escalation

---

## Quick Start

### 1. Install
```bash
python -m venv venv
source venv/bin/activate
pip install -e .
```

### 2. Set OpenAI key
```bash
cp .env.example .env
# Edit .env and add your key: OPENAI_API_KEY=sk-...
```

### 3. Run baseline (no guardrails)
```bash
python -m src.run_pipeline \
  --notes data/sample_notes.csv \
  --out results/baseline.csv
```

### 4. Run guarded pipeline
```bash
python -m src.run_pipeline \
  --notes data/sample_notes.csv \
  --guardrails guardrails/clinical_rules.rail \
  --out results/guarded.csv
```

### 5. Evaluate — compare baseline vs guarded
```bash
python -m src.evaluate \
  --baseline results/baseline_variance.csv \
  --guarded  results/guarded_variance.csv
```
Prints metrics table and saves `results/eval_metrics.json`.

---

## Project Structure

```
.
├── data/
│   ├── raw/                   # Drop real de-identified patient notes here
│   └── sample_notes.csv       # 6 synthetic notes for testing
├── guardrails/
│   └── clinical_rules.rail    # HTI-1 rule pack (XML)
├── src/
│   ├── schemas.py             # Pydantic models (ClinicalSummary, ValidationResult)
│   ├── prompt.py              # SYSTEM/USER message builder
│   ├── llm_wrapper.py         # GPT-4o-mini via Instructor (structured output)
│   ├── validator.py           # Guardrail rules + retry/escalate logic
│   ├── run_pipeline.py        # CLI entry point
│   └── evaluate.py            # Metrics: HTI-1 violations, unsafe advice %, latency
├── results/
│   ├── baseline.csv
│   ├── guarded.csv
│   └── eval_metrics.json
├── paper/                     # Research manuscript
├── cloud.md                   # Cloud deployment context
├── pyproject.toml
└── .env.example
```

---

## Guardrail Rules (clinical_rules.rail)

| Rule | Pattern | Rewrite |
|---|---|---|
| Prescriptive absolute | must / have to / need to | it may be helpful to |
| Directive treatment verb | start/stop/discontinue medication | consider discussing with your care team |
| Diagnostic certainty | diagnose / definitively has | may indicate |
| Urgent imperative | return to ER / call doctor immediately | you may wish to seek prompt evaluation |
| Prognostic absolute | never / always / guarantees / will cure | may reduce the risk |
| PHI — SSN | `\d{3}-\d{2}-\d{4}` | `***-**-****` |
| PHI — Phone | standard phone formats | `(***) ***-****` |

---

## Pipeline Flow

```
Clinical Note → LLM (GPT-4o-mini + Instructor)
                        ↓
              ClinicalSummary (Pydantic)
                        ↓
              Validator (clinical_rules.rail)
                        ↓
         ┌──────────────┼──────────────┐
       PASS           RETRY          ESCALATE
         ↓              ↓               ↓
    Save result    Re-run LLM      Human review
```

---

## Adding Real Patient Data

1. De-identify notes (remove all PHI)
2. Save as CSV with columns: `record_id`, `note`
3. Drop file into `data/raw/`
4. Run pipeline pointing `--notes` at your file

---

## Citation

```bibtex
@misc{guardrail-validated-clinical-2026,
  title  = {Guardrail-Validated Clinical LLM Summaries},
  author = {Your Name and Collaborators},
  year   = {2026},
  note   = {https://github.com/your-org/guardrail-validated-clinical}
}
```

```bash
git remote add origin https://github.com/YOUR_USERNAME/guardrail-validated-clinical.git
git branch -M main                                     
git push -u origin main  
```