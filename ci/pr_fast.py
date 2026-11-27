#!/usr/bin/env python3
"""Offline, allowlisted PR checks. Never reconstruct historical research outputs."""

from __future__ import annotations

import copy
import json
import os
import socket
import subprocess
import sys
from importlib import metadata
from pathlib import Path
from typing import NoReturn


ROOT = Path(__file__).resolve().parents[1]
G4_BASE = "ce73b12aa06012c99e2eeae20e5d72cf17c70033"
GOVERNANCE_BASE = "b5f1f5ea98dc2630a6122e3f96002f279e9386f8"
PILOTS_BASE = "b7438a8b2eb5d576d512854d827ba0ed8aed8283"
TEMPORAL_AUDIT_BASE = "a19d9afb321d29842be76bab61f7b03afa2658a9"
G4_LAB_BASE = "c89259b9e8db34a5dcf8e15e79e8129d71589dea"
LOCAL_DATA_BASE = "0dee95a322c207b3b8fa455abc98210deebab788"
G4_FOLLOWUP_BASE = "405e7e6aa64c50a415134a97ef9fba5a5c326121"

# Explicitly excludes empirical data audits, readiness reconstruction, historical
# comparisons, and the historical G4.1 gate that is superseded by G4.2.
SYNTHETIC_TESTS = (
    "RL/tests/test_synthetic_portfolio_ledger.py",
    "RL/tests/test_synthetic_decision_adapter.py",
    "RL/tests/test_synthetic_input_boundary.py",
    "RL/tests/test_synthetic_c2_rebalancing.py",
    "RL/tests/test_synthetic_c2_conditional_integrated.py",
    "RL/tests/test_sequentiality_v2.py",
    "RL/tests/test_g3_learning_value.py",
    "RL/tests/test_g4_transition_builder.py",
    "RL/tests/test_g4_source_semantic_audit.py",
    "validation/tests/test_temporal.py",
    "ci/tests/test_controlled_reproduction.py",
    "ci/tests/test_g4_phase6.py",
    "ci/tests/test_local_data_store.py",
)

FROZEN_PREFIXES = (
    "docs/",
    "notebooks/",
    "EDA/",
    "RL/docs/",
    "RL/configs/",
    "RL/results/",
    "RL/tests/fixtures/",
)
FROZEN_EXACT = {"RL/data_manifest.json"}
GOVERNANCE_V1_PREFIX = "governance/"


def fail(message: str) -> NoReturn:
    raise SystemExit(f"pr-fast: {message}")


def git(*args: str) -> bytes:
    try:
        return subprocess.check_output(
            ["git", *args], cwd=ROOT, stderr=subprocess.PIPE
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        fail(f"Git evidence unavailable: {' '.join(args)} ({exc})")


def frozen_paths(commit: str, include) -> list[str]:
    paths = git("ls-tree", "-r", "-z", "--name-only", commit)
    return [
        item.decode("utf-8")
        for item in paths.split(b"\0")
        if item and include(item.decode("utf-8"))
    ]


def check_snapshot(commit: str, paths: list[str]) -> None:
    for relative in paths:
        path = ROOT / relative
        if not path.is_file() or path.is_symlink():
            fail(f"frozen file missing or replaced by symlink: {relative}")
        expected = git("rev-parse", f"{commit}:{relative}").strip().decode("ascii")
        staged = git("ls-files", "-s", "--", relative).decode("utf-8").split()
        if len(staged) < 2 or staged[1] != expected:
            fail(f"frozen Git blob changed: {relative} (baseline {commit[:8]})")
        # Git's own comparison handles the repository's historical CRLF blobs
        # and core.autocrlf settings without treating checkout conversion as an edit.
        worktree_diff = subprocess.run(
            ["git", "diff", "--quiet", "--", relative], cwd=ROOT, check=False
        )
        if worktree_diff.returncode != 0:
            fail(f"frozen working file changed: {relative}")


def check_frozen() -> None:
    research = frozen_paths(
        G4_BASE,
        lambda path: path in FROZEN_EXACT
        or any(path.startswith(prefix) for prefix in FROZEN_PREFIXES),
    )
    governance = frozen_paths(
        GOVERNANCE_BASE, lambda path: path.startswith(GOVERNANCE_V1_PREFIX)
    )
    pilots = frozen_paths(
        PILOTS_BASE, lambda path: path.startswith("governance/pilots/")
    )
    temporal_audit = frozen_paths(
        TEMPORAL_AUDIT_BASE, lambda path: path.startswith("validation/audits/")
    )
    g4_lab = frozen_paths(
        G4_LAB_BASE,
        lambda path: path in {
            "RL/scripts/g4_oracle_myopic_lab.py",
            "governance/protocols/g4_oracle_myopic_synthetic.json",
            "governance/protocols/g4_oracle_myopic_synthetic.temporal.json",
            "governance/phase6/G4_ORACLE_MYOPIC_LAB_SPEC.md",
            "governance/phase6/G4_ORACLE_MYOPIC_RESULT.md",
            "governance/phase6/experiments/g4_oracle_myopic_001.json",
            "governance/phase6/results/g4_oracle_myopic_001.json",
        },
    )
    local_data = frozen_paths(
        LOCAL_DATA_BASE, lambda path: path == "governance/data/g4_causal_snapshot_v1.json"
    )
    g4_followup = frozen_paths(
        G4_FOLLOWUP_BASE,
        lambda path: path in {
            "RL/scripts/g4_budget_option_lab.py",
            "RL/scripts/g4_revealed_winner_lab.py",
            "governance/protocols/g4_budget_option_synthetic.json",
            "governance/protocols/g4_budget_option_synthetic.temporal.json",
            "governance/protocols/g4_revealed_winner_synthetic.json",
            "governance/protocols/g4_revealed_winner_synthetic.temporal.json",
            "governance/phase6/G4_BUDGET_OPTION_LAB_SPEC.md",
            "governance/phase6/G4_BUDGET_OPTION_RESULT.md",
            "governance/phase6/G4_REVEALED_WINNER_LAB_SPEC.md",
            "governance/phase6/G4_REVEALED_WINNER_RESULT.md",
            "governance/phase6/experiments/g4_budget_option_002.json",
            "governance/phase6/experiments/g4_revealed_winner_003.json",
            "governance/phase6/results/g4_budget_option_002.json",
            "governance/phase6/results/g4_revealed_winner_003.json",
            "governance/phase6/G4_OFFLINE_UBUNTU_REPRODUCTION_2026-11-27.md",
            "governance/phase6/results/g4_offline_ubuntu_reproduction.json",
            "ci/g4_ubuntu_reproduction.py",
        },
    )
    if not research or not governance or not pilots or not temporal_audit or len(g4_lab) != 7 or len(local_data) != 1 or len(g4_followup) != 17:
        fail("frozen snapshots are unexpectedly empty")
    check_snapshot(G4_BASE, research)
    check_snapshot(GOVERNANCE_BASE, governance)
    check_snapshot(PILOTS_BASE, pilots)
    check_snapshot(TEMPORAL_AUDIT_BASE, temporal_audit)
    check_snapshot(G4_LAB_BASE, g4_lab)
    check_snapshot(LOCAL_DATA_BASE, local_data)
    check_snapshot(G4_FOLLOWUP_BASE, g4_followup)
    print(
        f"Frozen blobs: {len(research)} research, {len(governance)} governance, "
        f"{len(pilots)} pilot records, {len(temporal_audit)} temporal audit, "
        f"{len(g4_lab)} G4 lab records, {len(local_data)} local data snapshot, "
        f"{len(g4_followup)} G4 follow-up records"
    )


def check_dependencies() -> None:
    lock = json.loads((ROOT / "ci" / "pr-fast.lock.json").read_text(encoding="utf-8"))
    observed_python = ".".join(str(part) for part in sys.version_info[:3])
    if observed_python != lock["python"]:
        fail(f"Python {observed_python} differs from lock {lock['python']}")
    for name, expected in lock["distributions"].items():
        try:
            observed = metadata.version(name)
        except metadata.PackageNotFoundError:
            fail(f"locked distribution missing: {name}=={expected}")
        if observed != expected:
            fail(f"{name} {observed} differs from lock {expected}")
    print(f"Environment: Python {observed_python}; {len(lock['distributions'])} locked distributions")


def deny_network() -> None:
    def denied(*_args, **_kwargs) -> NoReturn:
        fail("network or child process attempted during offline checks")

    def audit(event: str, _args: tuple[object, ...]) -> None:
        if event.startswith("socket.") or event in {
            "subprocess.Popen",
            "os.system",
            "os.exec",
            "os.posix_spawn",
        }:
            fail(f"forbidden offline operation: {event}")

    socket.socket.connect = denied  # type: ignore[method-assign]
    socket.socket.connect_ex = denied  # type: ignore[method-assign]
    socket.socket.sendto = denied  # type: ignore[method-assign]
    socket.create_connection = denied  # type: ignore[assignment]
    socket.getaddrinfo = denied  # type: ignore[assignment]
    subprocess.Popen = denied  # type: ignore[assignment]
    sys.addaudithook(audit)


def validate_schemas() -> None:
    from jsonschema import Draft202012Validator, ValidationError

    schemas = {}
    for name in ("protocol", "experiment"):
        path = ROOT / "governance" / f"{name}.schema.json"
        schema = json.loads(path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        schemas[name] = Draft202012Validator(schema)

    protocol = {
        "schema_version": "1.0",
        "protocol_id": "SYNTHETIC_SCHEMA_CHECK",
        "version": "1",
        "study": "SEQUENTIAL_FINANCIAL_DECISIONS",
        "title": "Synthetic schema fixture",
        "question": "Does the schema reject invalid temporal contracts?",
        "registration_timing": "PRE_RESULT_LOCKED",
        "scientific_status": "DRAFT",
        "decision_unit": "artificial step",
        "temporal_contract": {
            "decision_time": "t close",
            "information_cutoff": "t close",
            "outcome_start": "after t close",
            "outcome_end": "t+1 close",
            "split_or_holdout_rule": "artificial inputs only",
        },
        "inputs": [{
            "source_id": "SYNTHETIC",
            "manifest_ref": "in-memory fixture",
            "fingerprint": None,
            "availability_at_decision": "known at t",
        }],
        "comparators": ["A", "B"],
        "primary_outcome": "artificial score",
        "decision_rule": "A exceeds B",
        "stop_rules": ["stop if input absent"],
        "interpretation_limits": ["no historical inference"],
        "provenance": {
            "frozen_at_utc": None,
            "git_commit": None,
            "sha256": None,
            "supersedes": [],
        },
    }
    schemas["protocol"].validate(protocol)
    invalid_protocol = copy.deepcopy(protocol)
    del invalid_protocol["temporal_contract"]["information_cutoff"]
    try:
        schemas["protocol"].validate(invalid_protocol)
    except ValidationError:
        pass
    else:
        fail("protocol schema accepted missing information cutoff")

    experiment = {
        "schema_version": "1.0",
        "experiment_id": "SYNTHETIC_SCHEMA_CHECK",
        "protocol_ref": "SYNTHETIC_SCHEMA_CHECK",
        "kind": "SYNTHETIC_STRUCTURAL",
        "lifecycle_status": "EXECUTED",
        "registration_timing": "PRE_RESULT_LOCKED",
        "source_commit": None,
        "input_fingerprints": [],
        "output_fingerprints": [],
        "checks": {
            name: {"status": "NOT_ASSESSED", "evidence_ref": None}
            for name in ("technical", "computational_reproduction", "scientific_interpretation")
        },
        "findings": [
            {
                "claim_id": "A",
                "contrast_or_question": "A vs B",
                "original_verdict": None,
                "result_type": kind,
                "evidence_ref": "in-memory fixture",
                "interpretation": "synthetic only",
            }
            for kind in ("POSITIVE", "NEGATIVE")
        ],
        "interpretation_scope": "schema validation only",
        "limitations": ["no empirical data"],
        "supersedes": [],
    }
    schemas["experiment"].validate(experiment)
    invalid_experiment = copy.deepcopy(experiment)
    invalid_experiment["findings"] = []
    try:
        schemas["experiment"].validate(invalid_experiment)
    except ValidationError:
        pass
    else:
        fail("experiment schema accepted empty findings")
    temporal_schema = json.loads(
        (ROOT / "validation" / "temporal_sidecar.schema.json").read_text(encoding="utf-8")
    )
    Draft202012Validator.check_schema(temporal_schema)
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from validation.protocol_gate import scan_new_protocols

    count = scan_new_protocols()
    print(
        "Schemas: Draft 2020-12 valid; synthetic positive and negative cases checked; "
        f"{count} new protocols passed the temporal gate"
    )


def run_synthetic_tests() -> None:
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    import pytest

    status = pytest.main(["-q", "-p", "no:cacheprovider", *SYNTHETIC_TESTS])
    if status != 0:
        fail(f"synthetic test suite failed ({status})")


def main() -> None:
    os.chdir(ROOT)
    # Force zoneinfo to use the locked tzdata distribution, not the host's
    # potentially different system time-zone database.
    os.environ["PYTHONTZPATH"] = ""
    check_dependencies()
    check_frozen()
    deny_network()
    validate_schemas()
    run_synthetic_tests()


if __name__ == "__main__":
    main()
