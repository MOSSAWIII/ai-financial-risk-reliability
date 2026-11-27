#!/usr/bin/env python3
"""Recover frozen G4.2 causal inputs from two independently verified CI artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import stat
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

ARTIFACTS = {
    13871098312: {
        "run_id": 43056193204,
        "head_sha": "7b44668660b52e66df5a60856b8575740a684502",
        "sha256": "4f2dff1f6a30378505291e528cf48b42b56d6a7f089ebc40b566e74814e62a82",
    },
    13871018691: {
        "run_id": 43056556439,
        "head_sha": "448629f42ffa27c5d87d7cc15c96d82b10b5fac4",
        "sha256": "2495efc8be90fabfcc5d9998a4dc4efded1b3aa152f30760fb4cc6ba548c5752",
    },
}
MAX_MEMBER = 30_000_000
MAX_TOTAL = 100_000_000


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def inspect_archive(path: Path, artifact_id: int, expected_assets: dict[str, str], frozen: dict) -> dict:
    archive_bytes = path.read_bytes()
    expected = ARTIFACTS[artifact_id]
    if digest(archive_bytes) != expected["sha256"]:
        raise ValueError(f"artifact {artifact_id}: ZIP digest mismatch")
    members: dict[str, bytes] = {}
    total = 0
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            name = info.filename
            pure = PurePosixPath(name)
            if name in members or pure.is_absolute() or ".." in pure.parts or "\\" in name or ":" in name:
                raise ValueError(f"artifact {artifact_id}: unsafe or duplicate member {name!r}")
            if info.is_dir():
                continue
            if stat.S_ISLNK(info.external_attr >> 16) or info.flag_bits & 1:
                raise ValueError(f"artifact {artifact_id}: link or encrypted member {name!r}")
            total += info.file_size
            if info.file_size > MAX_MEMBER or total > MAX_TOTAL:
                raise ValueError(f"artifact {artifact_id}: oversized archive")
            data = archive.read(info)
            if len(data) != info.file_size:
                raise ValueError(f"artifact {artifact_id}: member size mismatch")
            members[name] = data
    names = {
        *(f"{asset.lower()}_historical_slice_sha256-{sha}.json" for asset, sha in expected_assets.items()),
        "g4_weekly_market_transitions.jsonl",
        "g4_weekly_market_transitions.report.json",
        "source_audit_report.json",
    }
    if set(members) != names:
        raise ValueError(f"artifact {artifact_id}: unexpected member set")
    source_report = json.loads(members["source_audit_report.json"])
    transition_report = json.loads(members["g4_weekly_market_transitions.report.json"])
    for asset, sha in expected_assets.items():
        name = f"{asset.lower()}_historical_slice_sha256-{sha}.json"
        data = members[name]
        if digest(data) != sha:
            raise ValueError(f"artifact {artifact_id}: {asset} causal digest mismatch")
        json.loads(data)
        source = source_report["sources"][asset]
        if source["canonical_file"] != name or source["canonical_sha256"] != sha or source["canonical_bytes"] != len(data):
            raise ValueError(f"artifact {artifact_id}: {asset} source audit disagrees")
    if source_report["verdict"] != "G4_HISTORICAL_SLICES_STRUCTURALLY_CONFORMANT":
        raise ValueError(f"artifact {artifact_id}: unexpected source audit verdict")
    for key in ("rows", "first_decision", "last_decision", "assets", "action_count", "state_lookback_weeks", "source_contract", "source_sha256", "transitions_sha256"):
        if transition_report[key] != frozen[key]:
            raise ValueError(f"artifact {artifact_id}: transition report {key} differs from freeze")
    transition_bytes = members["g4_weekly_market_transitions.jsonl"]
    if digest(transition_bytes) != frozen["transitions_sha256"]:
        raise ValueError(f"artifact {artifact_id}: transition bytes differ from freeze")
    if len(transition_bytes.splitlines()) != frozen["rows"]:
        raise ValueError(f"artifact {artifact_id}: transition row count differs from freeze")
    return {
        "artifact_id": artifact_id,
        "metadata": expected,
        "archive_path": str(path.resolve()),
        "archive_bytes": archive_bytes,
        "members": members,
        "source_report": source_report,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--artifact-dir", type=Path, required=True)
    parser.add_argument("--primary-store", type=Path, required=True)
    parser.add_argument("--mirror-store", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    repo = args.repo_root.resolve()
    output = args.output.resolve()
    if output.exists() or output.is_relative_to(repo) or args.primary_store.resolve() == args.mirror_store.resolve():
        raise ValueError("output must be new and outside repository; stores must differ")
    sys.path.insert(0, str(repo))
    from local_data.store import put_object, resolve_object

    snapshot = json.loads((repo / "governance/data/g4_causal_snapshot_v1.json").read_text(encoding="utf-8"))
    frozen = json.loads((repo / "RL/results/g4_problem_redesign/transition_build_report.json").read_text(encoding="utf-8"))
    assets = snapshot["assets"]
    if assets != frozen["source_sha256"] or snapshot["expected_transition_sha256"] != frozen["transitions_sha256"]:
        raise ValueError("snapshot and frozen transition report disagree")
    archives = [inspect_archive(args.artifact_dir / f"g4-source-semantic-audit-{id}.zip", id, assets, frozen) for id in ARTIFACTS]
    reference = archives[0]["members"]
    for asset, sha in assets.items():
        name = f"{asset.lower()}_historical_slice_sha256-{sha}.json"
        if reference[name] != archives[1]["members"][name]:
            raise ValueError(f"causal slice differs between artifacts: {asset}")
    for name in ("g4_weekly_market_transitions.jsonl", "g4_weekly_market_transitions.report.json"):
        if reference[name] != archives[1]["members"][name]:
            raise ValueError(f"transition evidence differs between artifacts: {name}")
    report = {
        "schema_version": "g4-artifact-recovery-1.0",
        "recovered_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_repository": "MOSSAWIII/ai-financial-risk-reliability",
        "source_mode": "historical_github_actions_artifacts",
        "primary_store": str(args.primary_store.resolve()),
        "mirror_store": str(args.mirror_store.resolve()),
        "artifacts": [],
        "causal_objects": {},
        "transition_evidence_sha256": frozen["transitions_sha256"],
        "transition_rows_in_artifacts": frozen["rows"],
        "transition_rebuild_performed": False,
        "g4_1_raw_audit_reproduced": False,
        "network_used_during_artifact_acquisition": True,
        "network_used_during_ingestion": False,
        "frozen_protocols_modified": False,
    }
    for asset, sha in assets.items():
        name = f"{asset.lower()}_historical_slice_sha256-{sha}.json"
        paths = [put_object(root, reference[name], sha) for root in (args.primary_store, args.mirror_store)]
        report["causal_objects"][asset] = {"sha256": sha, "bytes": len(reference[name]), "primary_path": str(paths[0]), "mirror_path": str(paths[1])}
    for archive in archives:
        aid = archive["artifact_id"]
        source = archive["source_report"]["sources"]
        evidence = {
            "zip": (archive["archive_bytes"], archive["metadata"]["sha256"]),
            "source_audit_report": (archive["members"]["source_audit_report.json"], digest(archive["members"]["source_audit_report.json"])),
            "transition_report": (archive["members"]["g4_weekly_market_transitions.report.json"], digest(archive["members"]["g4_weekly_market_transitions.report.json"])),
            "transition_jsonl": (archive["members"]["g4_weekly_market_transitions.jsonl"], frozen["transitions_sha256"]),
        }
        stored = {}
        for label, (payload, sha) in evidence.items():
            paths = [put_object(root, payload, sha) for root in (args.primary_store, args.mirror_store)]
            stored[label] = {"sha256": sha, "bytes": len(payload), "primary_path": str(paths[0]), "mirror_path": str(paths[1])}
        report["artifacts"].append({
            "artifact_id": aid,
            "run_id": archive["metadata"]["run_id"],
            "head_sha": archive["metadata"]["head_sha"],
            "archive_sha256": archive["metadata"]["sha256"],
            "archive_bytes": len(archive["archive_bytes"]),
            "source_audit_verdict": archive["source_report"]["verdict"],
            "raw_source_sha256": {asset: source[asset]["raw_sha256"] for asset in assets},
            "raw_sha_matches_g4_1": {asset: source[asset]["raw_sha_matches_g4_1"] for asset in assets},
            "stored_evidence": stored,
        })
    for root in (args.primary_store, args.mirror_store):
        for sha in assets.values():
            resolve_object(root, sha)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"status": "RECOVERED", "assets": list(assets), "output": str(output)}))


if __name__ == "__main__":
    main()
