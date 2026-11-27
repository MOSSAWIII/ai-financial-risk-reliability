#!/usr/bin/env python3
"""Copy all verified manifest files into a local content-addressed store and mirror."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from controlled_reproduction import ROOT, inspect_entry, manifest_records, preflight_archive
from pr_fast import check_dependencies, check_frozen

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from local_data.store import put_object, sha256_file


def seed(archive: Path, store_root: Path, mirror_root: Path) -> dict:
    check_dependencies()
    check_frozen()
    preflight_archive(archive)
    report = {
        "schema_version": "project-local-store-seed-1.0",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "manifest_commit": "ce73b12aa06012c99e2eeae20e5d72cf17c70033",
        "primary_store_root": str(store_root.resolve()),
        "mirror_store_root": str(mirror_root.resolve()),
        "datasets": [],
        "network_accessed": False,
        "original_sources_modified": False,
    }
    for entry in manifest_records().values():
        inspected = inspect_entry(archive, entry)
        item = {"id": entry["id"], "status": inspected["status"], "objects": []}
        if inspected["status"] == "MATCH":
            for file in inspected["files"]:
                source = archive / file["path"]
                payload = source.read_bytes()
                digest = file["expected_sha256"]
                primary = put_object(store_root, payload, digest)
                mirror = put_object(mirror_root, payload, digest)
                if sha256_file(source) != digest:
                    raise ValueError(f"source changed during copy: {entry['id']}")
                item["objects"].append({
                    "source_path": file["path"], "sha256": digest, "bytes": len(payload),
                    "primary": str(primary), "mirror": str(mirror),
                })
        report["datasets"].append(item)
    report["counts"] = {
        status: sum(item["status"] == status for item in report["datasets"])
        for status in sorted({item["status"] for item in report["datasets"]})
    }
    report["objects_copied_or_verified"] = sum(len(item["objects"]) for item in report["datasets"])
    report["unique_sha256"] = len({obj["sha256"] for item in report["datasets"] for obj in item["objects"]})
    declared = {
        file["path"] for item in report["datasets"]
        for file in inspect_entry(archive, manifest_records()[item["id"]])["files"]
    }
    excluded = {store_root.resolve(), (archive / "data/processed/rl/g4_causal_store").resolve()}
    unmanifested = []
    for base, dirs, files in os.walk(archive / "data"):
        dirs[:] = [name for name in dirs if (Path(base) / name).resolve() not in excluded]
        for name in files:
            path = Path(base) / name
            relative = path.relative_to(archive).as_posix()
            if relative not in declared:
                unmanifested.append({"path": relative, "bytes": path.stat().st_size, "sha256": sha256_file(path), "status": "UNCLASSIFIED_NOT_AUTHORIZED"})
    report["unmanifested_local_files"] = sorted(unmanifested, key=lambda item: item["path"])
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--store-root", type=Path)
    parser.add_argument("--mirror-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    archive = args.archive_root.resolve()
    store_root = (args.store_root or archive / "data/processed/science_store").resolve()
    mirror_root = args.mirror_root.resolve()
    output = args.output.resolve()
    if store_root == mirror_root:
        raise SystemExit("primary and mirror roots must differ")
    if output.exists() or output.is_relative_to(ROOT) or output.is_relative_to(archive):
        raise SystemExit("report output must be new and outside both worktrees")
    report = seed(archive, store_root, mirror_root)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"counts": report["counts"], "objects": report["objects_copied_or_verified"], "unique": report["unique_sha256"], "report": str(output)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
