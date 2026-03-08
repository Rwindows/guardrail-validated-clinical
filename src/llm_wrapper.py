"""
GPT-4o-mini LLM call via Instructor.

Instructor extracts a structured ClinicalSummary (Pydantic) directly —
no regex parsing, no manual confidence extraction, no silent failures.
"""

import instructor
from openai import OpenAI

from src.prompt import SYSTEM_PROMPT
from src.schemas import ClinicalSummary


class LLMWrapper:
    def __init__(self, model: str = "gpt-4o-mini"):
        self.model = model
        self.client = instructor.from_openai(OpenAI())

    def generate(self, note: str) -> ClinicalSummary:
        return self.client.chat.completions.create(
            model=self.model,
            temperature=0.0,
            max_tokens=600,
            response_model=ClinicalSummary,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": note},
            ],
        )
