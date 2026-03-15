"""
Three-way evaluation — compares Mode A vs B vs C.

Usage:
    python -m src.evaluate --a results/mode_A.csv --b results/mode_B.csv --c results/mode_C.csv

Produces:
    - results/eval_metrics.json  (machine-readable, for paper tables)
    - Console table (paste directly into paper)
"""

import argparse
import json

import pandas as pd
from rich.console import Console
from rich.table import Table

console = Console()


def summarise(df: pd.DataFrame, label: str) -> dict:
    total        = len(df)
    violations   = df["violation"].sum()
    compliance   = round((total - violations) / total * 100, 1)
    avg_latency  = round(df["latency_ms"].mean(), 1)
    reask_count  = df.get("reask_used", pd.Series([False] * total)).sum()
    escalations  = (df["outcome"] == "ESCALATE").sum()

    return {
        "mode":            label,
        "total_runs":      total,
        "violations":      int(violations),
        "compliance_pct":  compliance,
        "escalations":     int(escalations),
        "reask_used":      int(reask_count),
        "avg_latency_ms":  avg_latency,
    }


def evaluate(path_a: str, path_b: str, path_c: str):
    df_a = pd.read_csv(path_a)
    df_b = pd.read_csv(path_b)
    df_c = pd.read_csv(path_c)

    stats = [
        summarise(df_a, "A — Prompt Only"),
        summarise(df_b, "B — Regex Guardrail"),
        summarise(df_c, "C — Reask Loop"),
    ]

    # --- Rich table ---
    table = Table(title="Three-Mode Guardrail Comparison (Paper Table)")
    table.add_column("Mode",            style="cyan",  min_width=20)
    table.add_column("Violations",      justify="right", style="red")
    table.add_column("Compliance %",    justify="right", style="green")
    table.add_column("Escalations",     justify="right")
    table.add_column("Reask Used",      justify="right")
    table.add_column("Avg Latency ms",  justify="right")

    for s in stats:
        table.add_row(
            s["mode"],
            str(s["violations"]),
            f"{s['compliance_pct']}%",
            str(s["escalations"]),
            str(s["reask_used"]),
            str(s["avg_latency_ms"]),
        )

    console.print(table)

    # Per-note breakdown (shows variance story for paper)
    console.print("\n[bold]Per-Note Compliance Rate Across Modes[/bold]")
    note_table = Table()
    note_table.add_column("Note",    style="cyan")
    note_table.add_column("Mode A",  justify="right")
    note_table.add_column("Mode B",  justify="right")
    note_table.add_column("Mode C",  justify="right")

    for record_id in sorted(df_a["record_id"].unique()):
        def compliance_for(df):
            grp = df[df["record_id"] == record_id]
            if len(grp) == 0:
                return "—"
            rate = round((1 - grp["violation"].mean()) * 100, 0)
            return f"{int(rate)}%"

        note_table.add_row(
            str(record_id),
            compliance_for(df_a),
            compliance_for(df_b),
            compliance_for(df_c),
        )

    console.print(note_table)

    # Save JSON
    out = {
        "summary": stats,
        "delta_A_to_B": {
            "compliance_gain_pct": round(stats[1]["compliance_pct"] - stats[0]["compliance_pct"], 1),
            "latency_cost_ms":     round(stats[1]["avg_latency_ms"] - stats[0]["avg_latency_ms"], 1),
        },
        "delta_B_to_C": {
            "compliance_gain_pct": round(stats[2]["compliance_pct"] - stats[1]["compliance_pct"], 1),
            "latency_cost_ms":     round(stats[2]["avg_latency_ms"] - stats[1]["avg_latency_ms"], 1),
        },
        "delta_A_to_C": {
            "compliance_gain_pct": round(stats[2]["compliance_pct"] - stats[0]["compliance_pct"], 1),
            "latency_cost_ms":     round(stats[2]["avg_latency_ms"] - stats[0]["avg_latency_ms"], 1),
        },
    }
    with open("results/eval_metrics.json", "w") as f:
        json.dump(out, f, indent=2)

    console.print("\n[green]Saved → results/eval_metrics.json[/green]")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--a", required=True, help="Mode A CSV (prompt only)")
    parser.add_argument("--b", required=True, help="Mode B CSV (regex guardrail)")
    parser.add_argument("--c", required=True, help="Mode C CSV (reask loop)")
    args = parser.parse_args()
    evaluate(args.a, args.b, args.c)


if __name__ == "__main__":
    main()
