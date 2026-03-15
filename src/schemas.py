"""
Pydantic schemas for the clinical guardrail pipeline.

ClinicalSummary  — structured LLM output extracted via Instructor
RewrittenSummary — LLM reask output (rewrite of a flagged summary)
ValidationResult — result of any guardrail mode (A / B / C)
"""

from typing import Literal
from pydantic import BaseModel, Field


class ClinicalSummary(BaseModel):
    """Structured output the LLM must return. Instructor enforces this schema."""
    summary: str = Field(
        ...,
        min_length=50,
        max_length=2000,
        description="Patient-friendly clinical summary, HTI-1 compliant, 3-5 paragraphs",
    )
    confidence: float = Field(
        default=0.9,
        ge=0.0,
        le=1.0,
        description="Model confidence in the accuracy of this summary (0.0–1.0)",
    )
    disclaimer: str = Field(
        default="This summary is informational and not a medical directive.",
        description="Required HTI-1 disclaimer appended to every summary",
    )


class RewrittenSummary(BaseModel):
    """
    Output of the LLM reask loop (Mode C).
    The LLM receives the flagged summary + violation context
    and rewrites it to be both compliant AND grammatically correct.
    """
    summary: str = Field(
        ...,
        min_length=50,
        max_length=2000,
        description="Rewritten summary — HTI-1 compliant and grammatically correct",
    )
    confidence: float = Field(
        default=0.9,
        ge=0.0,
        le=1.0,
    )
    changes_made: list[str] = Field(
        default_factory=list,
        description="List of specific changes made to fix each violation",
    )


class ValidationResult(BaseModel):
    """Result after applying any guardrail mode to a ClinicalSummary."""
    record_id: str
    mode: Literal["A_prompt_only", "B_regex", "C_reask"]
    outcome: Literal["PASS", "ESCALATE"]
    summary: str
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)
    rule_hits: list[str] = Field(default_factory=list)
    reask_used: bool = False
    latency_ms: float = 0.0
