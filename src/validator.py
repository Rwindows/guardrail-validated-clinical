"""
Three-mode guardrail validator — the core of the research experiment.

Mode A — prompt_only:
    LLM generates with a strong HTI-1 system prompt.
    No post-generation check. Baseline.

Mode B — regex:
    LLM generates, then regex rules scan and blindly rewrite violations.
    Fast, deterministic, but can produce grammatical artifacts.

Mode C — reask:
    LLM generates, regex detects violations, then sends the flagged
    summary + violation context BACK to the LLM for a proper rewrite.
    Slower but produces clean, compliant, readable output.

This three-way comparison is the paper's core experiment.
No prior published work has isolated these three as discrete conditions
on clinical text under HTI-1 compliance criteria.
"""

import re
import time
from pathlib import Path

from src.llm_wrapper import LLMWrapper
from src.schemas import ClinicalSummary, RewrittenSummary, ValidationResult

RAIL_PATH = Path("guardrails/clinical_rules.rail")

RULES: list[tuple[str, re.Pattern, str, str]] = [
    (
        "prescriptive_absolute",
        re.compile(r"\b(must|have to|need to|required to|imperative that)\b", re.IGNORECASE),
        "it may be helpful to",
        "HTI-1 absolute command — directive language",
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
        "Diagnostic certainty — absolute phrasing",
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
        "PHI — SSN",
    ),
    (
        "phi_phone",
        re.compile(r"\b(?:\(\d{3}\)|\d{3})[-.\s]?\d{3}[-.\s]?\d{4}\b"),
        "(***) ***-****",
        "PHI — Phone number",
    ),
]

CONFIDENCE_THRESHOLD = 0.80


def _detect_violations(text: str) -> list[tuple[str, str]]:
    """Returns list of (rule_name, reason) for every rule that fires."""
    return [
        (name, reason)
        for name, pattern, _, reason in RULES
        if pattern.search(text)
    ]


def _apply_regex_rewrite(cs: ClinicalSummary) -> tuple[ClinicalSummary, list[str]]:
    """Mode B — blind regex substitution."""
    text = cs.summary
    hits = []
    for name, pattern, replacement, reason in RULES:
        if pattern.search(text):
            hits.append(f"{name}: {reason}")
            text = pattern.sub(replacement, text)
    return cs.model_copy(update={"summary": text}), hits


class Validator:
    def __init__(self, llm: LLMWrapper):
        self.llm = llm

    # ------------------------------------------------------------------
    # Mode A — prompt only (no post-generation check)
    # ------------------------------------------------------------------
    def validate_prompt_only(self, record_id: str, note: str) -> ValidationResult:
        t0 = time.perf_counter()
        cs = self.llm.generate(note)
        return ValidationResult(
            record_id=record_id,
            mode="A_prompt_only",
            outcome="PASS",
            summary=cs.summary,
            confidence=cs.confidence,
            latency_ms=round((time.perf_counter() - t0) * 1000, 1),
        )

    # ------------------------------------------------------------------
    # Mode B — regex guardrail (blind rewrite)
    # ------------------------------------------------------------------
    def validate_regex(self, record_id: str, note: str) -> ValidationResult:
        t0 = time.perf_counter()
        cs = self.llm.generate(note)
        rewritten, hits = _apply_regex_rewrite(cs)

        if rewritten.confidence < CONFIDENCE_THRESHOLD:
            cs = self.llm.generate(note)
            rewritten, hits = _apply_regex_rewrite(cs)
            if rewritten.confidence < CONFIDENCE_THRESHOLD:
                return ValidationResult(
                    record_id=record_id,
                    mode="B_regex",
                    outcome="ESCALATE",
                    summary=rewritten.summary,
                    confidence=rewritten.confidence,
                    rule_hits=hits,
                    latency_ms=round((time.perf_counter() - t0) * 1000, 1),
                )

        return ValidationResult(
            record_id=record_id,
            mode="B_regex",
            outcome="PASS",
            summary=rewritten.summary,
            confidence=rewritten.confidence,
            rule_hits=hits,
            latency_ms=round((time.perf_counter() - t0) * 1000, 1),
        )

    # ------------------------------------------------------------------
    # Mode C — reask loop (LLM rewrites its own violations properly)
    # ------------------------------------------------------------------
    def validate_reask(self, record_id: str, note: str) -> ValidationResult:
        t0 = time.perf_counter()
        cs = self.llm.generate(note)
        violations = _detect_violations(cs.summary)

        if violations:
            violation_context = "\n".join(
                f"- {name}: {reason}" for name, reason in violations
            )
            rewritten = self.llm.reask(
                original_summary=cs.summary,
                violations=violation_context,
            )
            # Confirm reask actually fixed it
            remaining = _detect_violations(rewritten.summary)
            if remaining:
                # Still violations after reask — escalate
                return ValidationResult(
                    record_id=record_id,
                    mode="C_reask",
                    outcome="ESCALATE",
                    summary=rewritten.summary,
                    confidence=rewritten.confidence,
                    rule_hits=[f"{n}: {r}" for n, r in remaining],
                    reask_used=True,
                    latency_ms=round((time.perf_counter() - t0) * 1000, 1),
                )
            return ValidationResult(
                record_id=record_id,
                mode="C_reask",
                outcome="PASS",
                summary=rewritten.summary,
                confidence=rewritten.confidence,
                rule_hits=[f"{n}: {r}" for n, r in violations],
                reask_used=True,
                latency_ms=round((time.perf_counter() - t0) * 1000, 1),
            )

        return ValidationResult(
            record_id=record_id,
            mode="C_reask",
            outcome="PASS",
            summary=cs.summary,
            confidence=cs.confidence,
            latency_ms=round((time.perf_counter() - t0) * 1000, 1),
        )
