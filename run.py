"""Original TrueState portable solution. Apache-2.0; sample data is synthetic."""
import argparse
import csv
import hashlib
import json
import math
import statistics
import sys
from datetime import date, datetime, timezone
from pathlib import Path

SOLUTION_ID = 'operational-investigation'
SOLUTION_NAME = 'Operational change investigation'

def number(value, field="value"):
    try:
        result = float(value)
    except (ValueError, TypeError):
        raise ValueError(f"{field} must be a number") from None
    if not math.isfinite(result):
        raise ValueError(f"{field} must be finite")
    return result

def require(rows, fields):
    if not rows:
        raise ValueError("The input CSV has no observations")
    missing = set(fields) - set(rows[0])
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(sorted(missing)))

def read_rows(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError("CSV headers must be present and unique")
        rows = list(reader)
        if any(None in row for row in rows):
            raise ValueError("A CSV row has more values than its header")
        return rows

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def analyze(rows):
    require(rows, ["period", "segment", "revenue", "units"])
    totals = {"prior": {"revenue": 0.0, "units": 0.0}, "current": {"revenue": 0.0, "units": 0.0}}
    groups = {}
    observed = set()
    for row in rows:
        period = row["period"].strip().lower()
        if period not in totals:
            raise ValueError("period must be prior or current")
        if not row["segment"].strip():
            raise ValueError("segment must not be empty")
        observed.add(period)
        segment = groups.setdefault(row["segment"], {"prior": 0.0, "current": 0.0})
        revenue, units = number(row["revenue"], "revenue"), number(row["units"], "units")
        if units < 0:
            raise ValueError("units must be non-negative")
        totals[period]["revenue"] += revenue; totals[period]["units"] += units
        segment[period] += revenue
    if observed != {"prior", "current"}:
        raise ValueError("Both prior and current observations are required")
    change = totals["current"]["revenue"] - totals["prior"]["revenue"]
    details = [{"segment": name, **value, "change": value["current"] - value["prior"]} for name, value in groups.items()]
    details.sort(key=lambda value: abs(value["change"]), reverse=True)
    reconciliation = sum(value["change"] for value in details) - change
    return {"method": "Additive prior/current revenue decomposition by observed segment.", "metrics": {"prior_revenue": totals["prior"]["revenue"], "current_revenue": totals["current"]["revenue"], "revenue_change": change, "relative_change": change / totals["prior"]["revenue"] if totals["prior"]["revenue"] else None, "segment_reconciliation_error": reconciliation}, "segments": details, "totals": totals, "findings": [f"Revenue changed by {change:.2f} across {len(details)} segments.", f"The largest absolute segment change is {details[0]['segment']}: {details[0]['change']:.2f}.", "Segment contributions reconcile to the aggregate change within floating-point precision."], "limitations": ["This describes where a change appears; it does not identify its cause.", "Prior and current windows must have comparable duration, scope, currency and definitions.", "Missing segments are treated as zero observed revenue; source completeness must be checked separately."]}

def report(analysis):
    lines = ["# " + SOLUTION_NAME, "", analysis["method"], "", "## Calculated metrics", "", "| Metric | Value |", "| --- | ---: |"]
    for key, value in analysis.get("metrics", {}).items():
        shown = "Not available" if value is None else format(value, ".6g") if isinstance(value, float) else str(value)
        lines.append("| " + key.replace("_", " ") + " | " + shown + " |")
    lines += ["", "## Findings", ""]
    lines += ["- " + item for item in analysis.get("findings", [])]
    lines += ["", "## Assumptions and limitations", ""]
    lines += ["- " + item for item in analysis.get("limitations", [])]
    lines += ["", "Detailed values are in `analysis.json`. Input, source and output hashes are in `provenance.json`.", ""]
    return "\n".join(lines)

def execute(input_file, output_dir):
    input_file = Path(input_file).resolve()
    output_dir = Path(output_dir).resolve()
    destinations = [(output_dir / name).resolve() for name in ("analysis.json", "report.md", "provenance.json")]
    if input_file in destinations:
        raise ValueError("Choose an output directory that will not overwrite the input CSV")
    rows = read_rows(input_file)
    analysis = {"schema_version": 1, "solution_id": SOLUTION_ID, "input_rows": len(rows), **analyze(rows)}
    output_dir.mkdir(parents=True, exist_ok=True)
    analysis_file = output_dir / "analysis.json"
    analysis_file.write_text(json.dumps(analysis, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    report_file = output_dir / "report.md"
    report_file.write_text(report(analysis), encoding="utf-8")
    root = Path(__file__).resolve().parent
    manifest_file = root / "manifest.json"
    manifest = json.loads(manifest_file.read_text())
    source_files = {name: sha(root / name) for name in ["manifest.json", *manifest["files"]]}
    provenance = {
        "schema_version": 1,
        "solution_id": SOLUTION_ID,
        "solution_version": manifest["version"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "python": sys.version.split()[0],
        "data_origin": "bundled_synthetic" if input_file == root / "sample.csv" else "user_supplied_not_verified",
        "input": {"name": input_file.name, "sha256": sha(input_file), "rows": len(rows)},
        "source_files": source_files,
        "outputs": {"analysis.json": sha(analysis_file), "report.md": sha(report_file)},
        "upstream_git_commit": None,
        "notes": "Source bytes are hashed. No upstream Git commit or production validation is inferred.",
    }
    (output_dir / "provenance.json").write_text(json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return analysis

def main():
    parser = argparse.ArgumentParser(description=SOLUTION_NAME)
    parser.add_argument("--input", type=Path, default=Path(__file__).with_name("sample.csv"))
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    args = parser.parse_args()
    try:
        analysis = execute(args.input, args.output_dir)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, "Input or execution error: " + str(error) + "\n")
    print(json.dumps({"status": "completed", "solution_id": SOLUTION_ID, "metrics": analysis.get("metrics", {}), "output_directory": str(args.output_dir)}, allow_nan=False))

if __name__ == "__main__":
    main()
