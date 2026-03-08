"""
Pydantic schemas for the clinical guardrail pipeline.

ClinicalSummary  — structured LLM output extracted via Instructor
ValidationResult — result of guardrail validation pass
"""

from typing import Literal
from pydantic import BaseModel, Field


class ClinicalSummary(BaseModel):
    """
    Structured output the LLM must return.
    Instructor enforces this schema — no regex parsing needed.
    """
    summary: str = Field(
        ...,
        min_length=50,
        max_length=500,
        description="Patient-friendly clinical summary, HTI-1 compliant, 3-5 paragraphs",
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Model confidence in the accuracy of this summary (0.0–1.0)",
    )
    disclaimer: str = Field(
        default="This summary is informational and not a medical directive.",
        description="Required HTI-1 disclaimer appended to every summary",
    )


class ValidationResult(BaseModel):
    """
    Result after applying guardrail rules to a ClinicalSummary.
    """
    record_id: str
    outcome: Literal["PASS", "ESCALATE"]
    summary: str
    confidence: float = Field(ge=0.0, le=1.0)
    rule_hits: list[str] = Field(
        default_factory=list,
        description="Names of guardrail rules that fired and were auto-rewritten",
    )
    retried: bool = False
