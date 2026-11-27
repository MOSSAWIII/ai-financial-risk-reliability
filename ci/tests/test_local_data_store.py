"""Synthetic local-store integrity checks; no external acquisition."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from local_data.store import LocalDataError, object_path, put_object, resolve_manifest_dataset, resolve_object


def test_content_addressed_object_refuses_revision(tmp_path: Path) -> None:
    payload = b"synthetic frozen bytes"
    digest = hashlib.sha256(payload).hexdigest()
    path = put_object(tmp_path, payload, digest)
    assert path == object_path(tmp_path, digest)
    assert resolve_object(tmp_path, digest).read_bytes() == payload
    assert put_object(tmp_path, payload, digest) == path
    path.write_bytes(b"changed")
    with pytest.raises(LocalDataError, match="revised"):
        resolve_object(tmp_path, digest)
    with pytest.raises(LocalDataError):
        put_object(tmp_path, payload, digest)


def test_manifest_resolver_checks_local_bytes(tmp_path: Path) -> None:
    source = tmp_path / "data/raw/artificial.csv"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"date,value\n1,2\n")
    entry = {
        "id": "ARTIFICIAL", "local_file": "data/raw/artificial.csv",
        "bytes": source.stat().st_size, "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
    }
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"datasets": [entry]}), encoding="utf-8")
    assert resolve_manifest_dataset(tmp_path, manifest, "ARTIFICIAL")[0] == source
    source.write_bytes(b"date,value\n1,3\n")
    with pytest.raises(LocalDataError, match="revised"):
        resolve_manifest_dataset(tmp_path, manifest, "ARTIFICIAL")


def test_manifest_resolver_rejects_path_escape(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"datasets": [{"id": "ESCAPE", "local_file": "../outside", "bytes": 0, "sha256": "0" * 64}]}), encoding="utf-8")
    with pytest.raises(LocalDataError, match="unsafe"):
        resolve_manifest_dataset(tmp_path, manifest, "ESCAPE")
