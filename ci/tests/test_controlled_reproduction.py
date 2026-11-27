"""Synthetic revision-detection checks; no historical experiments."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from controlled_reproduction import ReproductionBlocked, _data_path, inspect_entry


def test_manifest_input_revision_and_missing_file(tmp_path: Path) -> None:
    relative = "data/raw/artificial/source.bin"
    source = tmp_path / relative
    source.parent.mkdir(parents=True)
    source.write_bytes(b"frozen source")
    entry = {
        "id": "ARTIFICIAL", "status": "AUDITED", "local_file": relative,
        "sha256": hashlib.sha256(b"frozen source").hexdigest(), "bytes": 13,
    }
    assert inspect_entry(tmp_path, entry)["status"] == "MATCH"
    source.write_bytes(b"revised source")
    assert inspect_entry(tmp_path, entry)["files"][0]["status"] == "REVISED"
    source.unlink()
    assert inspect_entry(tmp_path, entry)["files"][0]["status"] == "MISSING"


def test_manifest_path_cannot_escape_archive(tmp_path: Path) -> None:
    with pytest.raises(ReproductionBlocked, match="unsafe manifest path"):
        _data_path(tmp_path, "../outside.bin")
