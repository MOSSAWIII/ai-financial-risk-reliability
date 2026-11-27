#!/usr/bin/env python3
"""Rebuild frozen G4.2 transitions on offline Ubuntu/Python 3.12 from a CI artifact."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import socket
import subprocess
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
G4_BASE = "ce73b12aa06012c99e2eeae20e5d72cf17c70033"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def audit_rows(rows: list[dict], expected: dict) -> dict:
    if len(rows) != expected["rows"]:
        raise ValueError("transition row count differs from frozen report")
    previous = None
    for index, row in enumerate(rows):
        decision = date.fromisoformat(row["decision_date"])
        cutoff = date.fromisoformat(row["information_cutoff"])
        outcome = date.fromisoformat(row["outcome_end_date"])
        if decision != cutoff or not decision < outcome:
            raise ValueError(f"row {index}: temporal order violated")
        if previous is not None and decision != previous:
            raise ValueError(f"row {index}: noncontiguous weekly transition")
        if set(row["features"]) != set(expected["assets"]) or set(row["outcome_gross_returns"]) != set(expected["assets"]):
            raise ValueError(f"row {index}: asset coverage differs")
        previous = outcome
    if rows[0]["decision_date"] != expected["first_decision"] or rows[-1]["decision_date"] != expected["last_decision"]:
        raise ValueError("decision endpoints differ")
    return {"rows_checked": len(rows), "first_decision": rows[0]["decision_date"], "last_decision": rows[-1]["decision_date"], "last_outcome_end": rows[-1]["outcome_end_date"]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    artifact = args.artifact_dir.resolve()
    output = args.output.resolve()
    if output.exists() or output.is_relative_to(ROOT) or output.is_relative_to(artifact):
        raise ValueError("output must be new and outside repository and artifact directory")
    if platform.system() != "Linux" or sys.version_info[:2] != (3, 12):
        raise ValueError("Ubuntu/Linux CPython 3.12 required")
    # The host's sysfs mount can show host interfaces even after unshare --net.
    # if_nameindex queries the active network namespace of this process.
    interfaces = sorted(name for _, name in socket.if_nameindex())
    if interfaces != ["lo"]:
        raise ValueError(f"network namespace not isolated: {interfaces}")
    expected = json.loads((ROOT / "RL/results/g4_problem_redesign/transition_build_report.json").read_text(encoding="utf-8"))
    snapshot = json.loads((ROOT / "governance/data/g4_causal_snapshot_v1.json").read_text(encoding="utf-8"))
    if expected["source_sha256"] != snapshot["assets"] or expected["transitions_sha256"] != snapshot["expected_transition_sha256"]:
        raise ValueError("snapshot differs from historical freeze")
    builder_path = ROOT / "RL/scripts/g4_transition_builder.py"
    frozen_builder = subprocess.check_output(["git", "show", f"{G4_BASE}:RL/scripts/g4_transition_builder.py"], cwd=ROOT)
    if builder_path.read_bytes() != frozen_builder:
        raise ValueError("transition builder differs from frozen Git blob")
    sys.path.insert(0, str(builder_path.parent))
    from g4_transition_builder import run_paths

    inputs = {}
    input_summary = {}
    for asset, digest in snapshot["assets"].items():
        path = artifact / f"{asset.lower()}_historical_slice_sha256-{digest}.json"
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"missing canonical slice: {asset}")
        payload = path.read_bytes()
        if sha256(payload) != digest:
            raise ValueError(f"canonical slice differs: {asset}")
        json.loads(payload)
        inputs[asset] = path
        input_summary[asset] = {"sha256": digest, "bytes": len(payload)}
    frozen_jsonl = artifact / "g4_weekly_market_transitions.jsonl"
    reference_bytes = frozen_jsonl.read_bytes()
    if sha256(reference_bytes) != expected["transitions_sha256"]:
        raise ValueError("artifact transition JSONL differs from frozen report")
    reference_rows = [json.loads(line) for line in reference_bytes.splitlines()]
    reference_audit = audit_rows(reference_rows, expected)
    with tempfile.TemporaryDirectory(prefix="g4-offline-rebuild-") as temp:
        rebuilt = Path(temp) / "transitions.jsonl"
        build_report = run_paths(inputs, rebuilt, "G4_CAUSAL_SLICE_SHA256")
        rebuilt_bytes = rebuilt.read_bytes()
        rebuilt_rows = [json.loads(line) for line in rebuilt_bytes.splitlines()]
        rebuilt_audit = audit_rows(rebuilt_rows, expected)
    compared_fields = ("rows", "first_decision", "last_decision", "assets", "action_count", "state_lookback_weeks", "source_contract", "source_sha256", "transitions_sha256")
    fields_match = all(build_report[key] == expected[key] for key in compared_fields)
    exact = sha256(rebuilt_bytes) == sha256(reference_bytes) and fields_match
    report = {
        "schema_version": "g4-offline-ubuntu-reproduction-1.0",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "EXACT_REPRODUCTION" if exact else "EXACT_HASH_DIVERGED",
        "python_version": sys.version,
        "platform": platform.platform(),
        "interfaces_inside_namespace": interfaces,
        "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip(),
        "frozen_builder_commit": G4_BASE,
        "frozen_builder_sha256": sha256(frozen_builder),
        "inputs": input_summary,
        "reference_transition_sha256": sha256(reference_bytes),
        "rebuilt_transition_sha256": sha256(rebuilt_bytes),
        "reference_audit": reference_audit,
        "rebuilt_audit": rebuilt_audit,
        "builder_report_matches_frozen": fields_match,
        "historical_policy_comparison_performed": False,
        "g4_1_raw_source_audit_performed": False,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"status": report["status"], "rebuilt_transition_sha256": report["rebuilt_transition_sha256"], "output": str(output)}, sort_keys=True))
    return 0 if exact else 2


if __name__ == "__main__":
    raise SystemExit(main())
