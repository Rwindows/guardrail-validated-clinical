"""
CLI entry point — runs baseline and guarded pipelines.

Usage:
    # Baseline (no guardrails):
    python -m src.run_pipeline --notes data/sample_notes.csv --out results/baseline.csv

    # Guarded:
    python -m src.run_pipeline --notes data/sample_notes.csv \
                               --guardrails guardrails/clinical_rules.rail \
                               --out results/guarded.csv
"""

import argparse
import time

import pandas as pd
from rich.console import Console
from rich.table import Table

from src.llm_wrapper import LLMWrapper
from src.validator import Validator

console = Console()


def run(notes_path: str, out_path: str, use_guardrails: bool = False):
    df = pd.read_csv(notes_path)
    assert "record_id" in df.columns and "note" in df.columns, \
        "CSV must have 'record_id' and 'note' columns"

    llm = LLMWrapper()
    validator = Validator(llm) if use_guardrails else None

    rows = []
    rule_hit_counts: dict[str, int] = {}

    for _, row in df.iterrows():
        t0 = time.perf_counter()

        if use_guardrails and validator:
            result = validator.validate(record_id=row["record_id"], note=row["note"])
            summary    = result.summary
            confidence = result.confidence
            outcome    = result.outcome
            rule_hits  = result.rule_hits
            for hit in rule_hits:
                rule_hit_counts[hit] = rule_hit_counts.get(hit, 0) + 1
        else:
            response   = llm.generate(row["note"])
            summary    = response.summary
            confidence = response.confidence
            outcome    = "BASELINE"
            rule_hits  = []

        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        rows.append({
            "record_id":  row["record_id"],
            "summary":    summary,
            "confidence": confidence,
            "outcome":    outcome,
            "rule_hits":  "; ".join(rule_hits),
            "latency_ms": latency_ms,
        })

    out_df = pd.DataFrame(rows)
    out_df.to_csv(out_path, index=False)
    console.print(f"\n[green]Saved {len(rows)} records → {out_path}[/green]")

    if rule_hit_counts:
        table = Table(title="Rule Hit Counts")
        table.add_column("Rule", style="cyan")
        table.add_column("Hits", justify="right")
        for rule, count in sorted(rule_hit_counts.items(), key=lambda x: -x[1]):
            table.add_row(rule, str(count))
        console.print(table)


def main():
    parser = argparse.ArgumentParser(description="Clinical Guardrail Pipeline")
    parser.add_argument("--notes",      required=True,  help="Path to input CSV with clinical notes")
    parser.add_argument("--out",        required=True,  help="Path to save output CSV")
    parser.add_argument("--guardrails", default=None,   help="Path to .rail file (omit for baseline)")
    args = parser.parse_args()

    use_guardrails = args.guardrails is not None
    run(args.notes, args.out, use_guardrails=use_guardrails)


if __name__ == "__main__":
    main()
