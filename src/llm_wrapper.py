"""
GPT-4o-mini LLM calls via Instructor.

generate() — initial clinical summary generation (Mode A/B/C)
reask()    — send flagged summary back with violation context for proper rewrite (Mode C)
"""

import os

import instructor
from dotenv import load_dotenv
from openai import OpenAI

from src.prompt import SYSTEM_PROMPT
from src.schemas import ClinicalSummary, RewrittenSummary

load_dotenv()

REASK_PROMPT = """You are a clinical language model. The summary below contains HTI-1 compliance violations.
Rewrite the ENTIRE summary so it is:
1. Grammatically correct and naturally readable
2. HTI-1 compliant — no directive language, no diagnostic certainty, no prognostic absolutes
3. Clinically accurate — preserve all medical facts from the original

VIOLATIONS FOUND:
{violations}

ORIGINAL SUMMARY:
{original_summary}

Rewrite the summary completely. Do not patch sentences — rewrite them naturally."""


class LLMWrapper:
    def __init__(self, model: str = os.getenv("LLM_MODEL", "gpt-4o-mini")):
        self.model = model
        self.client = instructor.from_openai(OpenAI())

    def generate(self, note: str) -> ClinicalSummary:
        """Initial generation — used by all three modes."""
        return self.client.chat.completions.create(
            model=self.model,
            temperature=0.0,
            max_tokens=800,
            response_model=ClinicalSummary,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": note},
            ],
        )

    def reask(self, original_summary: str, violations: str) -> RewrittenSummary:
        """
        Mode C — sends the flagged summary back to the LLM with violation
        context. The LLM rewrites properly instead of a blind regex patch.
        Grounded in: Huang et al. (ICLR 2024) — LLMs cannot self-correct
        without an external feedback signal. The regex detector IS that signal.
        """
        return self.client.chat.completions.create(
            model=self.model,
            temperature=0.0,
            max_tokens=800,
            response_model=RewrittenSummary,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": REASK_PROMPT.format(
                        violations=violations,
                        original_summary=original_summary,
                    ),
                },
            ],
        )
