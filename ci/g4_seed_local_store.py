#!/usr/bin/env python3
"""Seed local G4 causal objects from already verified local raw sources only."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from controlled_reproduction import ROOT, preflight_archive
from pr_fast import G4_BASE, check_dependencies, check_frozen, check_snapshot

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from local_data.store import put_object, resolve_manifest_dataset, sha256_file


AVAILABLE_RAW = {
    "SPY": "yahoo_spy_chart_ohlcv_20261019",
    "BIL": "yahoo_bil_chart_ohlcv_20261019",
}
SNAPSHOT = json.loads((ROOT / "governance/data/g4_causal_snapshot_v1.json").read_text(encoding="utf-8"))


def seed(archive: Path, store_root: Path, mirror_root: Path | None = None) -> dict:
    check_dependencies()
    check_frozen()
    check_snapshot(G4_BASE, ["RL/scripts/g4_source_semantic_audit.py", "RL/data_manifest.json"])
    preflight_archive(archive)
    sys.path.insert(0, str(ROOT / "RL/scripts"))
    from g4_source_semantic_audit import canonical_document

    report = {
        "schema_version": "g4-local-store-seed-1.0",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_commit": G4_BASE,
        "local_store_root": str(store_root.resolve()),
        "mirror_root": str(mirror_root.resolve()) if mirror_root is not None else None,
        "assets": {},
        "network_accessed": False,
        "original_sources_modified": False,
    }
    for asset, dataset_id in AVAILABLE_RAW.items():
        raw, entry = resolve_manifest_dataset(archive, ROOT / "RL/data_manifest.json", dataset_id)
        before = sha256_file(raw)
        projection, structure = canonical_document(raw.read_bytes(), asset)
        expected = SNAPSHOT["assets"][asset]
        if hashlib.sha256(projection).hexdigest() != expected:
            raise ValueError(f"{asset}: causal slice differs from frozen snapshot")
        object_file = put_object(store_root, projection, expected)
        mirror_file = put_object(mirror_root, projection, expected) if mirror_root is not None else None
        if sha256_file(raw) != before:
            raise ValueError(f"{asset}: original source changed during seed")
        report["assets"][asset] = {
            "source_id": dataset_id, "raw_sha256": entry["sha256"],
            "causal_sha256": expected, "object_path": str(object_file),
            "mirror_object_path": str(mirror_file) if mirror_file is not None else None,
            "canonical_bytes": len(projection), "structure": structure,
        }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--store-root", type=Path)
    parser.add_argument("--mirror-root", type=Path, help="independent local copy, never overwrites")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    archive = args.archive_root.resolve()
    store_root = (args.store_root or archive / "data/processed/rl/g4_causal_store").resolve()
    output = args.output.resolve()
    if output.exists() or output.is_relative_to(ROOT) or output.is_relative_to(archive):
        raise SystemExit("report output must be new and outside both worktrees")
    mirror_root = args.mirror_root.resolve() if args.mirror_root else None
    if mirror_root is not None and mirror_root == store_root:
        raise SystemExit("mirror root must differ from primary store")
    report = seed(archive, store_root, mirror_root)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"seeded": sorted(report["assets"]), "report": str(output)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
