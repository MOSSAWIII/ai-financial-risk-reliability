#!/usr/bin/env python3
"""Explicit local reproductions with frozen inputs and separate provenance reports."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path
from typing import Any

from pr_fast import G4_BASE, check_dependencies, check_frozen, check_snapshot


ROOT = Path(__file__).resolve().parents[1]
HISTORICAL_COMMIT = "8dd703dfad1f083cae7b5e462b75b26694139a81"
FAMA_ID = "ken_french_factors_daily_202608"
NOTEBOOKS = {
    f"fr-{index:02d}": f"notebooks/{index:02d}_{name}.ipynb"
    for index, name in (
        (1, "audit_cible_fama_french"),
        (2, "comprendre_volatilite_realisee"),
        (3, "previsibilite_simple"),
        (4, "fiabilite_conditionnelle_simple"),
        (5, "benchmark_cinq_modeles"),
        (6, "anatomie_sous_estimations_communes"),
        (7, "reconnaissance_risque_sous_estimation"),
    )
}
NOTEBOOKS["fr-eda-01"] = "EDA/01_nature_donnees_fama_french.ipynb"
NOTEBOOKS["rl-eda-01"] = "RL/EDA/01_reconstruction_rendements_totaux_SPY_BIL.ipynb"
NOTEBOOK_FINDINGS = {
    "fr-01": "TECHNICAL_ONLY", "fr-02": "INCONCLUSIVE",
    "fr-03": "POSITIVE_DESCRIPTIVE", "fr-04": "EX_POST_DIAGNOSTIC_ONLY",
    "fr-05": "POSITIVE_DESCRIPTIVE", "fr-06": "POSITIVE_DESCRIPTIVE",
    "fr-07": "NEGATIVE_TWO_PREDEFINED_ALERT_RULES",
    "fr-eda-01": "TECHNICAL_DESCRIPTIVE_ONLY",
    "rl-eda-01": "TECHNICAL_RECONSTRUCTION_ONLY",
}
RL_EDA_IDS = (
    "ssga_spy_nav_20261019", "ssga_bil_nav_20261019",
    "ssga_spdr_distributions_20261019", "nasdaq_spy_ohlcv_20261019",
    "ssga_spy_premium_discount_20261019",
)
PILOTS = {
    "synthetic-ledger": "synthetic_ledger.json",
    "positive-c1-c2": "positive_c1_c2_2024_2025.json",
    "blocked-2025-2026": "documentary_block_2025_2026.json",
}
ALL_CASES = tuple([*PILOTS, *NOTEBOOKS])


class ReproductionBlocked(Exception):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ReproductionBlocked(message)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _data_path(archive: Path, relative: str) -> Path:
    part = Path(relative)
    require(not part.is_absolute() and ".." not in part.parts, f"unsafe manifest path: {relative}")
    path = archive / part
    require(path.resolve().is_relative_to(archive.resolve()), f"source escapes archive: {relative}")
    return path


def manifest_records() -> dict[str, dict[str, Any]]:
    payload = json.loads((ROOT / "RL" / "data_manifest.json").read_text(encoding="utf-8"))
    records = {entry["id"]: entry for entry in payload["datasets"]}
    require(len(records) == len(payload["datasets"]), "duplicate manifest identifier")
    return records


def inspect_entry(archive: Path, entry: dict[str, Any]) -> dict[str, Any]:
    files = []
    declared = [(entry.get("local_file"), entry.get("sha256"), entry.get("bytes"))]
    declared += [
        (extra["local_file"], extra["sha256"], extra["bytes"])
        for extra in entry.get("additional_files", [])
    ]
    for relative, expected_sha, expected_bytes in declared:
        if not relative:
            continue
        path = _data_path(archive, relative)
        if not path.is_file():
            files.append({"path": relative, "status": "MISSING"})
        elif path.is_symlink():
            files.append({"path": relative, "status": "SYMLINK_UNACCEPTED"})
        else:
            size = path.stat().st_size
            observed_sha = sha256(path)
            status = "MATCH" if size == expected_bytes and observed_sha == expected_sha else "REVISED"
            files.append({
                "path": relative, "status": status, "bytes": size, "sha256": observed_sha,
                "expected_bytes": expected_bytes, "expected_sha256": expected_sha,
            })
    if not files:
        status = "NO_LOCAL_FILE"
    elif any(item["status"] == "MISSING" for item in files):
        status = "MISSING"
    elif any(item["status"] == "SYMLINK_UNACCEPTED" for item in files):
        status = "SYMLINK_UNACCEPTED"
    elif any(item["status"] == "REVISED" for item in files):
        status = "REVISED"
    else:
        status = "MATCH"
    return {"id": entry["id"], "manifest_status": entry["status"], "status": status, "files": files}


def inventory(archive: Path, selected: list[str] | None = None) -> list[dict[str, Any]]:
    entries = manifest_records()
    ids = selected if selected is not None else list(entries)
    require(all(item in entries for item in ids), "unknown manifest identifier")
    return [inspect_entry(archive, entries[item]) for item in ids]


def git_at(path: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(path), *args], stderr=subprocess.PIPE
    ).decode("utf-8").strip()


def preflight_archive(archive: Path) -> None:
    require(archive.is_dir(), f"archive root absent: {archive}")
    require(git_at(archive, "rev-parse", "HEAD") == HISTORICAL_COMMIT, "historical code commit differs")
    require(not git_at(archive, "status", "--porcelain"), "historical tracked/untracked worktree changed")


def notebook_environment() -> dict[str, str]:
    lock = json.loads((ROOT / "ci" / "notebooks.lock.json").read_text(encoding="utf-8"))
    try:
        observed = {name: metadata.version(name) for name in lock["distributions"]}
    except metadata.PackageNotFoundError as exc:
        raise ReproductionBlocked(f"notebook distribution missing: {exc}") from exc
    python = ".".join(str(item) for item in sys.version_info[:3])
    require(python == lock["python"], f"Python {python} differs from notebook lock")
    require(observed == lock["distributions"], "notebook distribution versions differ from lock")
    return {"python": python, **observed}


def pilot_source_ids(case: str) -> list[str]:
    if case == "synthetic-ledger":
        return []
    record = json.loads((ROOT / "governance" / "pilots" / PILOTS[case]).read_text(encoding="utf-8"))
    prefix = "RL/data_manifest.json:"
    return [item["ref"][len(prefix):] for item in record["input_fingerprints"] if item["ref"].startswith(prefix)]


def run_pilot(case: str, archive: Path) -> dict[str, Any]:
    command = [sys.executable, str(ROOT / "ci" / "pilot_reproduction.py"), "--case", case]
    if case != "synthetic-ledger":
        command += ["--archive-root", str(archive)]
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"}
    result = subprocess.run(command, cwd=ROOT, env=env, text=True, capture_output=True, timeout=360)
    require(result.returncode == 0, f"pilot failed: {result.stderr[-1200:] or result.stdout[-1200:]}")
    record = json.loads((ROOT / "governance" / "pilots" / PILOTS[case]).read_text(encoding="utf-8"))
    require(record["experiment_id"], "pilot record missing")
    return {
        "reproduction_class": "FROZEN_OUTPUTS_VERIFIED" if case != "synthetic-ledger" else "SYNTHETIC_TECHNICAL_ONLY",
        "historical_finding": record["findings"][0]["result_type"],
        "record": f"governance/pilots/{PILOTS[case]}",
        "record_sha256": sha256(ROOT / "governance" / "pilots" / PILOTS[case]),
        "runner_output": result.stdout.strip()[-1800:],
    }


# The kernel needs local loopback for Jupyter messaging. This Python guard denies
# external socket destinations after kernel startup; it is not OS network isolation.
KERNEL_GUARD = '''import socket
_original_connect = socket.socket.connect
_original_connect_ex = socket.socket.connect_ex
_original_getaddrinfo = socket.getaddrinfo
def _local(address):
    return isinstance(address, tuple) and address[0] in ("127.0.0.1", "::1", "localhost")
def _connect(self, address):
    if not _local(address): raise RuntimeError("external network forbidden in reproduction")
    return _original_connect(self, address)
def _connect_ex(self, address):
    if not _local(address): raise RuntimeError("external network forbidden in reproduction")
    return _original_connect_ex(self, address)
def _getaddrinfo(host, *args, **kwargs):
    if host not in ("127.0.0.1", "::1", "localhost"): raise RuntimeError("external DNS forbidden in reproduction")
    return _original_getaddrinfo(host, *args, **kwargs)
socket.socket.connect = _connect
socket.socket.connect_ex = _connect_ex
socket.getaddrinfo = _getaddrinfo
'''


def run_notebook(case: str, archive: Path, output: Path, sources: list[dict[str, Any]]) -> dict[str, Any]:
    import nbformat
    from nbclient import NotebookClient

    relative = NOTEBOOKS[case]
    check_snapshot(G4_BASE, [relative])
    notebook = nbformat.read(ROOT / relative, as_version=4)
    require(notebook.metadata.get("kernelspec", {}).get("name") == "python3", "non-Python notebook kernel")
    with tempfile.TemporaryDirectory(prefix="financial-reproduction-") as temporary:
        scratch = Path(temporary)
        if case == "rl-eda-01":
            code = "RL/scripts/reconstruct_total_returns.py"
            check_snapshot(G4_BASE, [code, "RL/data_manifest.json"])
            for item in (code, "RL/data_manifest.json"):
                destination = scratch / item
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(subprocess.check_output(
                    ["git", "show", f"{G4_BASE}:{item}"], cwd=ROOT, stderr=subprocess.PIPE
                ))
        copied_inputs = []
        for source in sources:
            for source_record in source["files"]:
                source_file = _data_path(archive, source_record["path"])
                destination = scratch / source_record["path"]
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source_file, destination)
                os.chmod(destination, stat.S_IREAD)
                require(sha256(destination) == source_record["expected_sha256"], "copied input differs")
                copied_inputs.append((destination, source_record["expected_sha256"]))
        guard = nbformat.v4.new_code_cell(KERNEL_GUARD)
        notebook.cells.insert(0, guard)
        env_values = {
            "MPLBACKEND": "Agg", "PYTHONDONTWRITEBYTECODE": "1",
            "MPLCONFIGDIR": str(scratch / ".matplotlib"),
            "IPYTHONDIR": str(scratch / ".ipython"),
            "JUPYTER_RUNTIME_DIR": str(scratch / ".jupyter_runtime"),
        }
        env_before = {name: os.environ.get(name) for name in env_values}
        os.environ.update(env_values)
        try:
            NotebookClient(notebook, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(scratch)}}).execute()
        finally:
            for name, old in env_before.items():
                if old is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = old
        notebook.cells.pop(0)
        require(all(sha256(path) == digest for path, digest in copied_inputs), "temporary input changed during execution")
        derived = []
        if case == "rl-eda-01":
            expected_outputs = {
                entry["local_file"]: entry["sha256"]
                for entry in manifest_records().values()
                if (entry.get("local_file") or "").startswith("data/processed/rl/")
            }
            derived = [
                {
                    "path": str(path.relative_to(scratch)).replace("\\", "/"),
                    "sha256": sha256(path),
                    "matches_frozen_manifest": (
                        sha256(path) == expected_outputs[str(path.relative_to(scratch)).replace("\\", "/")]
                        if str(path.relative_to(scratch)).replace("\\", "/") in expected_outputs else None
                    ),
                }
                for path in sorted((scratch / "data" / "processed" / "rl").glob("*")) if path.is_file()
            ]
    executed = output / f"{case}.ipynb"
    nbformat.write(notebook, executed)
    expected_derived = {
        "data/processed/rl/bil_nav_total_returns.csv",
        "data/processed/rl/spy_nav_total_returns.csv",
        "data/processed/rl/validation_report.json",
        "data/processed/rl/reconstruction_metadata.json",
    }
    derived_match = (
        {item["path"] for item in derived} == expected_derived
        and all(item["matches_frozen_manifest"] is True for item in derived)
    )
    return {
        "reproduction_class": (
            "FROZEN_DERIVED_OUTPUTS_VERIFIED_NOTEBOOK_OUTPUTS_NOT_COMPARED"
            if case == "rl-eda-01" and derived_match
            else "EXECUTION_ASSERTIONS_PASS_NOTEBOOK_OUTPUTS_NOT_COMPARED"
        ),
        "historical_finding": NOTEBOOK_FINDINGS[case],
        "source_notebook": relative,
        "source_git_blob": git_at(ROOT, "rev-parse", f"{G4_BASE}:{relative}"),
        "source_checkout_sha256": sha256(ROOT / relative),
        "executed_notebook": executed.name,
        "executed_notebook_sha256": sha256(executed),
        "code_cells_executed": sum(cell.cell_type == "code" for cell in notebook.cells),
        "derived_outputs": derived,
        "derived_outputs_match_frozen_manifest": derived_match if case == "rl-eda-01" else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("inventory", "run"))
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--case", choices=ALL_CASES)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    archive = args.archive_root.resolve()
    if args.action == "inventory":
        check_snapshot(G4_BASE, ["RL/data_manifest.json"])
        report = {"manifest_commit": G4_BASE, "archive": str(archive), "sources": inventory(archive)}
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    require(args.case is not None and args.output_dir is not None, "run requires --case and --output-dir")
    output = args.output_dir.resolve()
    require(not output.exists(), f"output directory already exists: {output}")
    require(not output.is_relative_to(ROOT) and not output.is_relative_to(archive), "output must be outside both worktrees")
    started = time.monotonic()
    report: dict[str, Any] = {
        "schema_version": "controlled-reproduction-1.0", "case": args.case,
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "governance_commit": git_at(ROOT, "rev-parse", "HEAD"),
        "runner_sha256": sha256(Path(__file__)),
        "historical_commit_required": HISTORICAL_COMMIT,
        "archive_root": str(archive), "status": "BLOCKED",
        "limitations": [
            "Windows Python-level network guard is not kernel-level network isolation.",
            "A local run is not an independent external reproduction.",
        ],
    }
    try:
        check_dependencies()
        check_frozen()
        preflight_archive(archive)
        ids = (list(RL_EDA_IDS) if args.case == "rl-eda-01" else [FAMA_ID]) if args.case in NOTEBOOKS else pilot_source_ids(args.case)
        sources = inventory(archive, ids)
        report["sources"] = sources
        require(all(item["status"] == "MATCH" for item in sources), "required input missing or revised")
        if args.case in NOTEBOOKS:
            report["environment"] = notebook_environment()
            output.mkdir(parents=True, exist_ok=False)
            report.update(run_notebook(args.case, archive, output, sources))
            if args.case == "rl-eda-01" and not report["derived_outputs_match_frozen_manifest"]:
                raise RuntimeError("reconstructed NAV outputs differ from frozen manifest")
        else:
            report["environment"] = {"python": ".".join(map(str, sys.version_info[:3]))}
            report.update(run_pilot(args.case, archive))
            output.mkdir(parents=True, exist_ok=False)
        require(inventory(archive, ids) == sources, "source revision detected during execution")
        report["status"] = "PASS"
    except (Exception, SystemExit) as exc:
        report["status"] = "BLOCKED" if isinstance(exc, (ReproductionBlocked, SystemExit)) else "FAILED"
        report["reason"] = f"{type(exc).__name__}: {exc}"[-1800:]
        if not output.exists():
            output.mkdir(parents=True, exist_ok=False)
    finally:
        report["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        report["elapsed_seconds"] = round(time.monotonic() - started, 3)
        (output / "provenance.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
        )
    print(json.dumps({"case": args.case, "status": report["status"], "report": str(output / "provenance.json")}, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
