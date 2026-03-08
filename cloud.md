# Cloud Deployment Context

This document describes what the cloud platform handles vs. what this application layer handles.
Read this before deploying or extending the pipeline.

---

## Responsibility Split

| Concern | Handled by | Details |
|---|---|---|
| PII / PHI detection | **Cloud** | AWS Comprehend Medical / Azure Health Data Services |
| HIPAA audit logging | **Cloud** | AWS CloudTrail / Azure Monitor |
| Network encryption | **Cloud** | TLS enforced at infra level |
| Rate limiting | **Cloud** | API Gateway |
| HTI-1 language compliance | **This app** | `clinical_rules.rail` hard-constraint layer |
| Confidence gating | **This app** | `validator.py` — retry if confidence < 0.80 |
| Structured output schema | **This app** | Pydantic `ClinicalSummary` via Instructor |
| Human escalation routing | **This app** | `outcome = ESCALATE` → downstream queue |

**Do not re-implement** what the cloud already guarantees (PII scrubbing, HIPAA logging). The application layer focuses only on clinical language compliance.

---

## AWS Deployment

### Services used
- **Amazon Bedrock** — swap `gpt-4o-mini` for a Bedrock model if needed
- **AWS Comprehend Medical** — pre-screen notes for PHI before they reach the LLM
- **AWS HealthLake** — store structured FHIR records alongside summaries
- **AWS Lambda** — run `run_pipeline.py` as a serverless function
- **Amazon S3** — store `data/raw/`, `results/`
- **AWS Secrets Manager** — store `OPENAI_API_KEY` (never in `.env` in production)

### Environment variables in production
```
OPENAI_API_KEY      → from AWS Secrets Manager
LOG_LEVEL           → INFO
RESULTS_BUCKET      → s3://your-bucket/results/
ESCALATION_QUEUE    → SQS queue URL for human review cases
```

---

## Azure Deployment

### Services used
- **Azure OpenAI Service** — host GPT-4o-mini within your tenant (data stays in region)
- **Azure Health Data Services** — PHI de-identification before LLM
- **Azure Functions** — run pipeline as a function app
- **Azure Blob Storage** — store data and results
- **Azure Key Vault** — store API keys

### Swapping to Azure OpenAI
Change one line in `src/llm_wrapper.py`:
```python
# From
from openai import OpenAI
self.client = instructor.from_openai(OpenAI())

# To
from openai import AzureOpenAI
self.client = instructor.from_openai(AzureOpenAI(
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
    api_key=os.environ["AZURE_OPENAI_KEY"],
    api_version="2024-02-01",
))
```

---

## What Happens at Each Stage

```
Patient Note (raw)
      ↓
[CLOUD] PHI scan → strip / reject if PHI found
      ↓
[APP]  LLM call → GPT-4o-mini via Instructor
      ↓
[APP]  Guardrail validator → clinical_rules.rail
      ↓
   PASS → [CLOUD] store to HealthLake / Blob
   ESCALATE → [CLOUD] push to SQS / Service Bus → human clinician
```

---

## Security Notes

- Never log raw patient notes — log only `record_id` and outcome
- The `.env` file is for local development only — use Secrets Manager / Key Vault in production
- All results CSVs in `results/` must be treated as PHI if real patient data was used
- Run `src/evaluate.py` only on de-identified outputs
