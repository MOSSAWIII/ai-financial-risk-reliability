#!/usr/bin/env python3
"""Read frozen G4 sources and reproduce transitions only when all inputs exist."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from controlled_reproduction import ROOT, inspect_entry, manifest_records, preflight_archive, sha256
from pr_fast import G4_BASE, check_dependencies, check_frozen, check_snapshot


SOURCE_IDS = {
    "SPY": "yahoo_spy_chart_ohlcv_20261019",
    "IEF": "yahoo_ief_chart_ohlcv_g4",
    "GLD": "yahoo_gld_chart_ohlcv_g4",
    "BIL": "yahoo_bil_chart_ohlcv_20261019",
}
ASSETS = tuple(SOURCE_IDS)
EXPECTED = json.loads((ROOT / "RL/results/g4_problem_redesign/transition_build_report.json").read_text(encoding="utf-8"))


def validate_rows(
    rows: list[dict[str, Any]], expected: dict[str, Any] = EXPECTED,
    last_outcome_end: str = "2026-10-16",
) -> dict[str, Any]:
    """Independent structural and time-order audit of every serialized row."""
    if len(rows) != expected["rows"]:
        raise ValueError(f"expected {expected['rows']} rows, got {len(rows)}")
    previous_decision: date | None = None
    previous_outcome: date | None = None
    for index, row in enumerate(rows):
        decision = date.fromisoformat(row["decision_date"])
        outcome = date.fromisoformat(row["outcome_end_date"])
        cutoff = date.fromisoformat(row["information_cutoff"])
        history_start = date.fromisoformat(row["history_start_52w"])
        if not history_start < decision == cutoff < outcome:
            raise ValueError(f"row {index}: temporal order violated")
        if previous_decision is not None and not previous_decision < decision:
            raise ValueError(f"row {index}: decisions not increasing")
        if previous_outcome is not None and previous_outcome != decision:
            raise ValueError(f"row {index}: prior outcome does not meet this decision")
        if set(row["features"]) != set(ASSETS) or set(row["outcome_gross_returns"]) != set(ASSETS):
            raise ValueError(f"row {index}: incomplete asset universe")
        covariance = row["covariance_52w_annualized"]
        if set(covariance) != set(ASSETS):
            raise ValueError(f"row {index}: incomplete covariance")
        for asset in ASSETS:
            features = row["features"][asset]
            if set(features) != {
                "log_return_1w", "log_return_4w", "log_return_13w",
                "volatility_13w_annualized", "volatility_52w_annualized",
            }:
                raise ValueError(f"row {index}: incomplete features for {asset}")
            if not all(isinstance(value, (int, float)) and math.isfinite(value) for value in features.values()):
                raise ValueError(f"row {index}: nonfinite feature for {asset}")
            gross = row["outcome_gross_returns"][asset]
            if not isinstance(gross, (int, float)) or not math.isfinite(gross) or gross <= 0:
                raise ValueError(f"row {index}: invalid outcome for {asset}")
            if set(covariance[asset]) != set(ASSETS):
                raise ValueError(f"row {index}: incomplete covariance row for {asset}")
            for other in ASSETS:
                value = covariance[asset][other]
                transpose = covariance[other][asset]
                if not math.isfinite(value) or not math.isclose(value, transpose, abs_tol=1e-10):
                    raise ValueError(f"row {index}: asymmetric or nonfinite covariance")
            variance = covariance[asset][asset]
            if variance < -1e-10:
                raise ValueError(f"row {index}: negative variance")
        previous_decision, previous_outcome = decision, outcome
    if rows[0]["decision_date"] != expected["first_decision"] or rows[-1]["decision_date"] != expected["last_decision"]:
        raise ValueError("first or last decision differs from frozen report")
    if rows[-1]["outcome_end_date"] != last_outcome_end:
        raise ValueError("last outcome end differs from frozen protocol")
    return {"rows_checked": len(rows), "first_decision": rows[0]["decision_date"], "last_decision": rows[-1]["decision_date"], "last_outcome_end": rows[-1]["outcome_end_date"]}


def run(archive: Path) -> dict[str, Any]:
    check_dependencies()
    check_frozen()
    check_snapshot(G4_BASE, [
        "RL/scripts/g4_source_semantic_audit.py", "RL/scripts/g4_transition_builder.py",
        "RL/configs/g4_transition_protocol.json", "RL/results/g4_problem_redesign/transition_build_report.json",
    ])
    preflight_archive(archive)
    sys.path.insert(0, str(ROOT / "RL/scripts"))
    from g4_source_semantic_audit import canonical_document
    from g4_transition_builder import run_paths

    records = manifest_records()
    report: dict[str, Any] = {
        "schema_version": "g4-local-reproduction-1.0",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "gate_sha256": sha256(Path(__file__)),
        "governance_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip(),
        "frozen_branch_commit": G4_BASE,
        "frozen_transition_sha256": EXPECTED["transitions_sha256"],
        "performance_comparison_performed": False,
        "source_results": {},
    }
    canonical: dict[str, bytes] = {}
    for asset, identifier in SOURCE_IDS.items():
        entry = records[identifier]
        inspected = inspect_entry(archive, entry)
        result: dict[str, Any] = {"manifest_id": identifier, "raw_status": inspected["status"]}
        if inspected["status"] == "MATCH":
            raw = archive / entry["local_file"]
            projection, observed = canonical_document(raw.read_bytes(), asset)
            digest = hashlib.sha256(projection).hexdigest()
            result.update({
                "raw_sha256": inspected["files"][0]["sha256"],
                "causal_sha256": digest,
                "causal_matches_frozen": digest == EXPECTED["source_sha256"][asset],
                "observed_structure": observed,
            })
            canonical[asset] = projection
        report["source_results"][asset] = result
    if len(canonical) != 4:
        report["status"] = "BLOCKED_MISSING_OR_REVISED_SOURCES"
        report["transition_check"] = "NOT_RUN"
        return report
    if not all(item["causal_matches_frozen"] for item in report["source_results"].values()):
        report["status"] = "DIVERGED_CAUSAL_SOURCES"
        report["transition_check"] = "NOT_RUN"
        return report
    with tempfile.TemporaryDirectory(prefix="g4-reproduction-") as temporary:
        scratch = Path(temporary)
        paths = {}
        for asset, payload in canonical.items():
            path = scratch / f"{asset.lower()}_causal.json"
            path.write_bytes(payload)
            paths[asset] = path
        output = scratch / "g4_weekly_market_transitions.jsonl"
        built = run_paths(paths, output, "G4_CAUSAL_SLICE_SHA256")
        rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
        row_check = validate_rows(rows)
        report["transition_check"] = {
            **row_check, "sha256": sha256(output),
            "matches_frozen_sha256": sha256(output) == EXPECTED["transitions_sha256"],
            "builder_report_matches_frozen": all(
                built[key] == EXPECTED[key]
                for key in ("rows", "first_decision", "last_decision", "assets", "action_count", "state_lookback_weeks", "source_contract", "source_sha256", "transitions_sha256")
            ),
        }
    report["status"] = (
        "VERIFIED" if report["transition_check"]["matches_frozen_sha256"]
        and report["transition_check"]["builder_report_matches_frozen"] else "DIVERGED_TRANSITIONS"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() or output.is_relative_to(ROOT) or output.is_relative_to(args.archive_root.resolve()):
        raise SystemExit("output must be a new file outside the research worktrees")
    report = run(args.archive_root.resolve())
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"status": report["status"], "output": str(output)}, sort_keys=True))
    return 0 if report["status"] == "VERIFIED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
