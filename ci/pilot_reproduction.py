#!/usr/bin/env python3
"""Three explicit offline pilot reproductions; never writes frozen artifacts."""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from decimal import Decimal
from importlib import metadata
from pathlib import Path
from typing import Any

from pr_fast import check_dependencies, check_frozen, check_snapshot, deny_network


ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "ci" / "pilots.lock.json").read_text(encoding="utf-8"))
RECORDS = ROOT / "governance" / "pilots"
RECORD_NAMES = {
    "synthetic-ledger": "synthetic_ledger.json",
    "positive-c1-c2": "positive_c1_c2_2024_2025.json",
    "blocked-2025-2026": "documentary_block_2025_2026.json",
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"pilot reproduction failed: {message}")


def git_at(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return result.stdout.decode("utf-8").strip()


def preflight_archive(root: Path, expected_commit: str) -> None:
    require(root.is_dir(), f"archive root absent: {root}")
    require(git_at(root, "rev-parse", "HEAD") == expected_commit, "historical code commit changed")
    require(not git_at(root, "status", "--porcelain"), "historical worktree has tracked or untracked changes")


def check_archive_dependencies() -> None:
    for name, expected in LOCK["historical_distributions"].items():
        try:
            observed = metadata.version(name)
        except metadata.PackageNotFoundError:
            raise SystemExit(f"pilot reproduction failed: historical distribution missing: {name}")
        require(observed == expected, f"{name} {observed} differs from lock {expected}")


def load_script(root: Path, module_name: str) -> Any:
    scripts = root / "RL" / "scripts"
    sys.path.insert(0, str(scripts))
    path = scripts / f"{module_name}.py"
    spec = importlib.util.spec_from_file_location(module_name, path)
    require(spec is not None and spec.loader is not None, f"cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checks(technical: str, reproduction: str, interpretation: str, evidence: str) -> dict[str, Any]:
    return {
        "technical": {"status": technical, "evidence_ref": evidence},
        "computational_reproduction": {
            "status": reproduction,
            "evidence_ref": evidence if reproduction == "PASS" else None,
        },
        "scientific_interpretation": {
            "status": interpretation,
            "evidence_ref": evidence if interpretation == "PASS" else None,
        },
    }


def synthetic_ledger() -> dict[str, Any]:
    from pytest import main as pytest_main

    expected = LOCK["synthetic_ledger"]

    class Counts:
        collected = 0
        passed = 0
        skipped = 0

        def pytest_sessionfinish(self, session: Any) -> None:
            self.collected = session.testscollected

        def pytest_runtest_logreport(self, report: Any) -> None:
            if report.when == "call" and report.passed:
                self.passed += 1
            if report.skipped:
                self.skipped += 1

    count = Counts()
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    status = pytest_main(
        ["-q", "-p", "no:cacheprovider", expected["test_path"]], plugins=[count]
    )
    require(status == 0, f"synthetic ledger tests failed ({status})")
    require(
        count.collected == count.passed == expected["expected_passed"] and count.skipped == 0,
        f"synthetic ledger count differs: {count.collected} collected, {count.passed} passed, {count.skipped} skipped",
    )
    evidence = "RL/docs/VALIDATION_REGISTRE_COMPTABLE_SYNTHETIQUE.md"
    return {
        "schema_version": "1.0",
        "experiment_id": "PILOT-SYNTHETIC-LEDGER",
        "protocol_ref": evidence,
        "kind": "TECHNICAL_VALIDATION",
        "lifecycle_status": "EXECUTED",
        "registration_timing": "UNKNOWN",
        "source_commit": LOCK["g4_snapshot"],
        "input_fingerprints": [],
        "output_fingerprints": [],
        "checks": checks("PASS", "NOT_ASSESSED", "NOT_ASSESSED", expected["test_path"]),
        "findings": [{
            "claim_id": "TECH-LEDGER-INVARIANTS",
            "contrast_or_question": "Synthetic accounting and temporal invariants",
            "original_verdict": None,
            "result_type": "TECHNICAL_ONLY",
            "evidence_ref": evidence,
            "interpretation": f"{count.passed} current synthetic tests passed; the frozen 2026-10-19 validation documented 29 at its own date. No market performance or byte-identical scientific output is claimed.",
        }],
        "interpretation_scope": "Technical validation with artificial inputs only",
        "limitations": ["Not a market simulator, backtest, or broker execution model"],
        "supersedes": [],
    }


def positive_c1_c2(root: Path) -> dict[str, Any]:
    module = load_script(root, "historical_c1_c2_comparison")
    expected = LOCK["positive_c1_c2"]
    result = module.run_experiment(root)
    output_dir = root / "RL" / "results" / "historical_c1_c2_2024_2025"
    module.check_outputs(result, output_dir)
    observed_hashes = {name: sha256(output_dir / name) for name in expected["output_sha256"]}
    require(observed_hashes == expected["output_sha256"], "C1-C2 frozen output hashes differ")
    require(len(result.comparisons) == expected["expected_complete_cells"], "C1-C2 cell count differs")
    require(len(result.runs) == expected["expected_runs"], "C1-C2 run count differs")
    require(
        sum(len(run.decisions) for run in result.runs) == expected["expected_c2_decisions"],
        "C1-C2 decision count differs",
    )
    require(result.source_fingerprint == expected["source_fingerprint"], "C1-C2 source fingerprint differs")
    require(result.strict_grid_sha256 == expected["strict_grid_sha256"], "strict grid differs")
    require(result.conditional_grid_sha256 == expected["conditional_grid_sha256"], "conditional grid differs")
    with (output_dir / "synthese_financiere.csv").open(newline="", encoding="utf-8") as stream:
        summary_row = next(csv.DictReader(stream))
    source_manifest = json.loads(summary_row["source_manifest"])
    require(len(source_manifest["data_sources"]) == 7, "C1-C2 source inventory differs")
    require(
        all(result.source_hashes[label] == entry["sha256"] for label, entry in source_manifest["data_sources"].items()),
        "C1-C2 observed source hashes differ from frozen manifest",
    )
    with (output_dir / "comparaison_appariee.csv").open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == 8, "paired C1-C2 table is incomplete")
    require(all(row["run_status"] == "COMPLETE" for row in rows), "C1-C2 row incomplete")
    require(
        all(Decimal(row["terminal_wealth_difference_usd"]) > 0 for row in rows),
        "C1-C2 positive contrast absent",
    )
    evidence = "RL/docs/PREMIERE_COMPARAISON_HISTORIQUE_C1_C2_2024_2025.md"
    return {
        "schema_version": "1.0",
        "experiment_id": "PILOT-POSITIVE-C1-C2-2024-2025",
        "protocol_ref": "RL/docs/VERROUILLAGE_INFORMATIONNEL_ET_CONTRAT_HISTORIQUE_C2.md",
        "kind": "HISTORICAL_COMPARISON",
        "lifecycle_status": "EXECUTED",
        "registration_timing": "PRE_RESULT_LOCKED",
        "source_commit": LOCK["historical_snapshot"],
        "input_fingerprints": [
            {"ref": "canonical C1-C2 source manifest fingerprint", "sha256": expected["source_fingerprint"]},
            {"ref": "strict documentary grid, canonical CRLF", "sha256": expected["strict_grid_sha256"]},
            {"ref": "conditional documentary grid, canonical CRLF", "sha256": expected["conditional_grid_sha256"]},
        ] + [
            {"ref": f"RL/data_manifest.json:{entry['id']}", "sha256": entry["sha256"]}
            for _, entry in sorted(source_manifest["data_sources"].items())
        ],
        "output_fingerprints": [
            {"ref": f"RL/results/historical_c1_c2_2024_2025/{name}", "sha256": digest}
            for name, digest in sorted(observed_hashes.items())
        ],
        "checks": checks("PASS", "PASS", "PASS", evidence),
        "findings": [{
            "claim_id": "C1-C2-TERMINAL-2024-2025",
            "contrast_or_question": "C2 minus C1 terminal wealth in eight locked cells",
            "original_verdict": "HISTORICAL_C1_C2_COMPARISON_VALIDATED",
            "result_type": "POSITIVE",
            "evidence_ref": evidence,
            "interpretation": "All eight paired differences are positive; the five frozen outputs match byte for byte.",
        }],
        "interpretation_scope": "One exploratory conditional SPY-BIL episode, 2024-05-29 through 2025-05-29",
        "limitations": [
            "Yahoo prices are retrospective execution proxies, not broker fills",
            "One episode does not establish general or out-of-sample superiority",
        ],
        "supersedes": [],
    }


def blocked_episode(root: Path) -> dict[str, Any]:
    module = load_script(root, "lock_second_historical_episode")
    expected = LOCK["blocked_2025_2026"]
    config, rows = module.build_lock(root)
    module.check_lock(config, rows)
    module.check_block_artifacts(config)
    report_dir = root / "RL" / "results" / "historical_c1_c2_2025_2026"
    observed_hashes = {name: sha256(report_dir / name) for name in expected["output_sha256"]}
    require(observed_hashes == expected["output_sha256"], "blocked-episode artifact hashes differ")
    status = json.loads((report_dir / "statut_validation_documentaire.json").read_text(encoding="utf-8"))
    require(status["validation_status"] == "DOCUMENTARY_BLOCK", "documentary block disappeared")
    require(status["performance_computed"] is False, "blocked episode claims performance")
    require(status["complete_cells"] == 0 and len(status["affected_cells"]) == 8, "blocked cell count differs")
    require(status["blocking_cycle"] == expected["expected_blocking_cycle"], "blocking cycle differs")
    require(status["blocking_date"] == expected["expected_blocking_date"], "blocking date differs")
    require(config["config_sha256"] == expected["configuration_sha256"], "locked configuration differs")
    require(config["coverage"]["common_sessions"] == expected["expected_sessions"], "session count differs")
    require(config["coverage"]["weekly_decisions"] == expected["expected_weekly_decisions"], "decision count differs")
    require(len(rows) == expected["expected_weekly_decisions"], "documentary grid count differs")
    require(
        {path.name for path in report_dir.iterdir() if path.is_file()} == set(expected["output_sha256"]),
        "unexpected blocked-episode result file present",
    )
    with (report_dir / "sources_configuration.csv").open(newline="", encoding="utf-8") as stream:
        source_rows = list(csv.DictReader(stream))
    require(len(source_rows) == 8, "blocked-episode source inventory differs")
    evidence = "RL/docs/REPLICATION_HISTORIQUE_C1_C2_2025_2026.md"
    return {
        "schema_version": "1.0",
        "experiment_id": "PILOT-DOCUMENTARY-BLOCK-2025-2026",
        "protocol_ref": "RL/tests/fixtures/historical_c1_c2_2025_2026_lock_v1.json",
        "kind": "DOCUMENTARY_GATE",
        "lifecycle_status": "BLOCKED",
        "registration_timing": "RETROSPECTIVE_LOCKED",
        "source_commit": LOCK["historical_snapshot"],
        "input_fingerprints": [
            {"ref": "locked episode configuration", "sha256": expected["configuration_sha256"]}
        ] + [
            {"ref": f"RL/data_manifest.json:{row['source_id']}", "sha256": row["sha256"]}
            for row in sorted(source_rows, key=lambda item: item["source_id"])
        ],
        "output_fingerprints": [
            {"ref": f"RL/results/historical_c1_c2_2025_2026/{name}", "sha256": digest}
            for name, digest in sorted(observed_hashes.items())
        ],
        "checks": checks("PASS", "PASS", "PASS", evidence),
        "findings": [{
            "claim_id": "SPY-OPEN-DOCUMENTARY-BLOCK-2026-04-20",
            "contrast_or_question": "Can the second paired C1-C2 episode be completed under its locked price rule?",
            "original_verdict": "DOCUMENTARY_BLOCK",
            "result_type": "DOCUMENTARY_BLOCK",
            "evidence_ref": evidence,
            "interpretation": "Cycle 47 is not evaluable; no terminal policy comparison is computed or inferred.",
        }],
        "interpretation_scope": "Documentary non-evaluability of the 2025-2026 SPY-BIL episode",
        "limitations": [
            "Does not establish whether C2's 2024-2025 advantage repeats or disappears",
            "Resolving the disputed SPY open requires an authorized primary source and versioned lock",
        ],
        "supersedes": [],
    }


def save_or_check(case: str, record: dict[str, Any], write: bool) -> None:
    from jsonschema import Draft202012Validator

    schema = json.loads((ROOT / "governance" / "experiment.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(record)
    rendered = json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    path = RECORDS / RECORD_NAMES[case]
    if write:
        require(not path.exists(), f"refusing to replace existing pilot record: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(rendered, encoding="utf-8", newline="\n")
    else:
        require(path.is_file() and path.read_text(encoding="utf-8") == rendered, f"pilot record differs: {path}")
    print(json.dumps({
        "case": case,
        "status": record["findings"][0]["result_type"],
        "technical": record["checks"]["technical"]["status"],
        "reproduction": record["checks"]["computational_reproduction"]["status"],
        "record": str(path),
    }, sort_keys=True))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=tuple(RECORD_NAMES), required=True)
    parser.add_argument("--archive-root", type=Path)
    parser.add_argument("--write", action="store_true", help="Create a new pilot record, never overwrite")
    args = parser.parse_args()
    os.chdir(ROOT)
    os.environ["PYTHONTZPATH"] = ""
    sys.dont_write_bytecode = True
    check_dependencies()
    check_frozen()
    if args.case == "synthetic-ledger":
        check_snapshot(
            LOCK["g4_snapshot"],
            ["RL/scripts/synthetic_portfolio_ledger.py", LOCK["synthetic_ledger"]["test_path"]],
        )
    else:
        require(args.archive_root is not None, "--archive-root required for historical pilots")
        check_archive_dependencies()
        preflight_archive(args.archive_root.resolve(), LOCK["historical_snapshot"])
    deny_network()
    if args.case == "synthetic-ledger":
        record = synthetic_ledger()
    elif args.case == "positive-c1-c2":
        record = positive_c1_c2(args.archive_root.resolve())
    else:
        record = blocked_episode(args.archive_root.resolve())
    save_or_check(args.case, record, args.write)


if __name__ == "__main__":
    main()
