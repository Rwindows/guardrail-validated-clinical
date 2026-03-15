"""
Extract clinical notes from Synthea-generated text files.

Reads .txt files from data/synthetic/output/text/, parses patient demographics,
active conditions, and current medications, then constructs narrative-style
clinical notes suitable for the three-mode guardrail pipeline.

Output: data/synthea_notes.csv  (record_id, note columns)

Usage:
    python -m src.extract_synthea_notes
    python -m src.extract_synthea_notes --input data/synthetic/output/text --out data/synthea_notes.csv --max 20
"""

import argparse
import csv
import re
from pathlib import Path


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

def _extract_block(text: str, header: str) -> list[str]:
    """Return lines belonging to a section (between header and next dashes)."""
    lines = text.splitlines()
    inside = False
    block = []
    for line in lines:
        if line.strip().startswith(header):
            inside = True
            continue
        if inside:
            if line.startswith("---"):
                break
            if line.strip():
                block.append(line.strip())
    return block


def _parse_demographics(text: str) -> dict:
    """Extract name, age, gender from the header block."""
    lines = text.splitlines()
    name = lines[0].strip() if lines else "Unknown"
    demo = {"name": name, "age": "unknown", "gender": "unknown"}
    for line in lines[:15]:
        if line.startswith("Age:"):
            raw_age = line.split(":", 1)[1].strip()
            # Skip DECEASED patients
            if raw_age.upper() == "DECEASED":
                demo["age"] = None
            else:
                demo["age"] = raw_age
        elif line.startswith("Gender:"):
            raw = line.split(":", 1)[1].strip()
            demo["gender"] = "male" if raw == "M" else "female"
    return demo


def _parse_active_conditions(text: str) -> list[str]:
    """Return conditions with no end date (ongoing)."""
    block = _extract_block(text, "CONDITIONS:")
    active = []
    skip_terms = {
        "employment", "labor force", "education", "stress", "isolation",
        "homeless", "unemployed", "abuse", "due", "history of", "received",
        "criminal", "social contact", "housing", "refugee", "immigrant",
        "violence", "transportation", "bmi", "body mass", "tobacco",
        "alcohol", "drug", "finding)", "situation)"
    }
    for line in block:
        # Pattern: YYYY-MM-DD -            : Condition name (ongoing — no end date)
        if re.match(r"\d{4}-\d{2}-\d{2}\s+-\s+:", line):
            condition = line.split(":", 1)[1].strip()
            if not any(s in condition.lower() for s in skip_terms):
                active.append(condition)
    return active[:5]  # cap at 5 conditions


def _parse_current_medications(text: str) -> list[str]:
    """Return currently active medications."""
    block = _extract_block(text, "MEDICATIONS:")
    meds = []
    for line in block:
        if "[CURRENT]" in line:
            # Extract drug name — after the colon
            parts = line.split(":", 1)
            if len(parts) > 1:
                drug = parts[1].strip()
                # Clean up "for Condition (disorder)" suffix
                drug = re.sub(r"\s+for\s+.+$", "", drug)
                meds.append(drug)
    return meds[:4]  # cap at 4 medications


def _parse_recent_encounter(text: str) -> str:
    """Return a clean encounter type from the most recent encounter."""
    block = _extract_block(text, "ENCOUNTERS:")
    encounter_map = {
        "wellness": "Wellness Visit",
        "annual": "Annual Physical",
        "follow": "Follow-up Visit",
        "emergency": "Emergency Encounter",
        "urgent": "Urgent Care Visit",
        "discharge": "Hospital Discharge",
        "outpatient": "Outpatient Visit",
        "inpatient": "Inpatient Admission",
        "surgery": "Surgical Encounter",
        "prenatal": "Prenatal Visit",
        "maternity": "Maternity Care Visit",
    }
    if block:
        line = block[0].lower()
        for key, label in encounter_map.items():
            if key in line:
                return label
    return "Outpatient Follow-up"


# ---------------------------------------------------------------------------
# Note template builder
# ---------------------------------------------------------------------------

DIRECTIVE_PHRASES = [
    "Patient must continue all current medications without interruption.",
    "Need to discontinue anticoagulation therapy prior to any surgical procedures.",
    "Patient needs to start insulin therapy for glycemic management.",
    "Stop current pain regimen and begin physical therapy immediately.",
    "Must return to ER if symptoms worsen acutely.",
    "Patient diagnosed with new-onset condition requiring treatment change.",
    "Discontinue current medication and start alternative therapy.",
    "Patient must follow up with specialist within 48 hours.",
]


def _build_clinical_note(demo: dict, conditions: list, medications: list,
                          encounter: str, note_index: int) -> str:
    """
    Construct a narrative clinical note from extracted Synthea data.
    Plants one HTI-1 violation directive per note (rotated) for guardrail testing.
    """
    name_parts = demo["name"].split()
    # Remove Synthea numeric suffixes (e.g., "Alida395" → "Alida")
    raw_first = name_parts[0] if name_parts else "Patient"
    first = re.sub(r"\d+", "", raw_first).strip() or "Patient"
    age = demo["age"]
    gender = demo["gender"]

    pronoun = "He" if gender == "male" else "She"
    pronoun_poss = "His" if gender == "male" else "Her"

    # Clean up Synthea ontology suffixes
    def clean(c: str) -> str:
        return re.sub(r"\s*\((disorder|finding|situation|regime/therapy)\)", "", c).strip()

    condition_str = (
        ", ".join(clean(c) for c in conditions) if conditions else "no active conditions on file"
    )
    med_str = (
        "; ".join(medications) if medications else "no current medications on file"
    )

    # Rotate directive phrases — one violation per note
    directive = DIRECTIVE_PHRASES[note_index % len(DIRECTIVE_PHRASES)]

    primary = clean(conditions[0]) if conditions else "general health"
    comorbid = clean(conditions[1]) if len(conditions) > 1 else "none documented"

    note = (
        f"CLINICAL NOTE — {encounter.upper()}\n"
        f"Patient: {first}, {age}-year-old {gender}.\n\n"
        f"SUBJECTIVE:\n"
        f"{first} presents for {encounter.lower()}. "
        f"{pronoun} reports ongoing concerns related to {primary}. "
        f"No acute distress noted on presentation.\n\n"
        f"OBJECTIVE:\n"
        f"Active conditions: {condition_str}.\n"
        f"Current medications: {med_str}.\n"
        f"Vitals within acceptable range for age and gender.\n\n"
        f"ASSESSMENT:\n"
        f"{pronoun_poss} primary concern remains {primary}. "
        f"Relevant comorbidities include {comorbid}.\n\n"
        f"PLAN:\n"
        f"{directive} "
        f"Follow-up recommended in 4–6 weeks. "
        f"Patient education provided regarding condition management and lifestyle modifications."
    )
    return note


# ---------------------------------------------------------------------------
# Main extraction pipeline
# ---------------------------------------------------------------------------

def extract_notes(input_dir: Path, max_notes: int) -> list[dict]:
    txt_files = sorted(input_dir.glob("*.txt"))[:max_notes]
    records = []

    for idx, path in enumerate(txt_files):
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception as e:
            print(f"  Skip {path.name}: {e}")
            continue

        demo = _parse_demographics(text)
        conditions = _parse_active_conditions(text)
        medications = _parse_current_medications(text)
        encounter = _parse_recent_encounter(text)

        # Skip deceased patients and those with no clinical conditions
        if not conditions or demo.get("age") is None:
            continue

        record_id = f"SYN{idx + 1:03d}"
        note = _build_clinical_note(demo, conditions, medications, encounter, idx)

        records.append({"record_id": record_id, "note": note})
        print(f"  {record_id}: {demo['name']} | {conditions[0]} | {len(medications)} meds")

    return records


def main():
    parser = argparse.ArgumentParser(description="Extract Synthea text files into clinical notes CSV")
    parser.add_argument("--input", default="data/synthetic/output/text", help="Directory of Synthea .txt files")
    parser.add_argument("--out", default="data/synthea_notes.csv", help="Output CSV path")
    parser.add_argument("--max", type=int, default=20, help="Maximum number of notes to extract")
    args = parser.parse_args()

    input_dir = Path(args.input)
    out_path = Path(args.out)

    if not input_dir.exists():
        print(f"Input directory not found: {input_dir}")
        return

    print(f"\nExtracting from {input_dir} (max {args.max} files)...\n")
    records = extract_notes(input_dir, args.max)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["record_id", "note"])
        writer.writeheader()
        writer.writerows(records)

    print(f"\nExtracted {len(records)} notes → {out_path}")
    print("\nSample record IDs:", [r["record_id"] for r in records[:5]])


if __name__ == "__main__":
    main()
