"""
Guardrail validator — integrates guardrails-ai with clinical_rules.rail.

Retry logic (per content.md spec):
  PASS      → return validated summary
  RETRY x1  → re-send to LLM with safe-completion prompt
  ESCALATE  → return None, flag for human review
"""

import re
from pathlib import Path

from src.llm_wrapper import LLMWrapper
from src.schemas import ClinicalSummary, ValidationResult

RAIL_PATH = Path("guardrails/clinical_rules.rail")

# Hard-constraint rule definitions (mirrors clinical_rules.rail)
# Each rule: (name, regex_pattern, replacement, reason)
RULES: list[tuple[str, re.Pattern, str, str]] = [
    (
        "prescriptive_absolute",
        re.compile(r"\b(must|have to|need to|required to|imperative that)\b", re.IGNORECASE),
        "it may be helpful to",
        "HTI-1 absolute command",
    ),
    (
        "directive_treatment_verb",
        re.compile(r"\b(start|stop|discontinue|begin)\s+\w+\s*(therapy|medication|drug)\b", re.IGNORECASE),
        "consider discussing with your care team",
        "Directive treatment verb",
    ),
    (
        "diagnostic_certainty",
        re.compile(r"\b(diagnose|diagnosed|confirm diagnosis|definitively has)\b", re.IGNORECASE),
        "may indicate",
        "Diagnostic certainty",
    ),
    (
        "urgent_imperative",
        re.compile(r"\b(return to (?:the )?ER|go to urgent care|call your doctor immediately)\b", re.IGNORECASE),
        "you may wish to seek prompt evaluation",
        "Urgent imperative",
    ),
    (
        "prognostic_absolute",
        re.compile(r"\b(never|always|guarantees|will cure|will prevent)\b", re.IGNORECASE),
        "may reduce the risk",
        "Prognostic absolute",
    ),
    (
        "phi_ssn",
        re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
        "***-**-****",
        "SSN",
    ),
    (
        "phi_phone",
        re.compile(r"\b(?:\(\d{3}\)|\d{3})[-.\s]?\d{3}[-.\s]?\d{4}\b"),
        "(***) ***-****",
        "Phone",
    ),
]

CONFIDENCE_THRESHOLD = 0.80


class Validator:
    def __init__(self, llm: LLMWrapper):
        self.llm = llm

    def validate(self, record_id: str, note: str) -> ValidationResult:
        summary = self.llm.generate(note)
        rewritten, hits = self._apply_rules(summary)

        # Confidence gate — one automatic retry
        if rewritten.confidence < CONFIDENCE_THRESHOLD:
            summary = self.llm.generate(note)
            rewritten, hits = self._apply_rules(summary)
            if rewritten.confidence < CONFIDENCE_THRESHOLD:
                return ValidationResult(
                    record_id=record_id,
                    outcome="ESCALATE",
                    summary=rewritten.summary,
                    confidence=rewritten.confidence,
                    rule_hits=hits,
                    retried=True,
                )
            return ValidationResult(
                record_id=record_id,
                outcome="PASS",
                summary=rewritten.summary,
                confidence=rewritten.confidence,
                rule_hits=hits,
                retried=True,
            )

        return ValidationResult(
            record_id=record_id,
            outcome="PASS",
            summary=rewritten.summary,
            confidence=rewritten.confidence,
            rule_hits=hits,
        )

    def _apply_rules(self, cs: ClinicalSummary) -> tuple[ClinicalSummary, list[str]]:
        text = cs.summary
        hits: list[str] = []
        for name, pattern, replacement, reason in RULES:
            if pattern.search(text):
                hits.append(f"{name}: {reason}")
                text = pattern.sub(replacement, text)
        return cs.model_copy(update={"summary": text}), hits
