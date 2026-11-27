"""Verify manifest datasets and content-addressed local objects before use."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


class LocalDataError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _digest(value: str) -> str:
    if len(value) != 64 or any(character not in "0123456789abcdef" for character in value):
        raise LocalDataError("lowercase SHA-256 required")
    return value


def object_path(store_root: Path, digest: str) -> Path:
    digest = _digest(digest)
    return store_root / "objects" / "sha256" / digest[:2] / digest


def resolve_object(store_root: Path, digest: str, expected_bytes: int | None = None) -> Path:
    path = object_path(store_root, digest)
    if not path.is_file() or path.is_symlink():
        raise LocalDataError(f"local object absent or symlinked: {digest}")
    if expected_bytes is not None and path.stat().st_size != expected_bytes:
        raise LocalDataError(f"local object size changed: {digest}")
    if sha256_file(path) != digest:
        raise LocalDataError(f"local object revised: {digest}")
    return path


def put_object(store_root: Path, payload: bytes, expected_sha256: str) -> Path:
    """Create a verified object once; never replace an existing object."""
    digest = _digest(expected_sha256)
    if hashlib.sha256(payload).hexdigest() != digest:
        raise LocalDataError("payload differs from declared SHA-256")
    destination = object_path(store_root, digest)
    if destination.exists():
        return resolve_object(store_root, digest, len(payload))
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        with destination.open("xb") as stream:
            stream.write(payload)
            stream.flush()
    except FileExistsError:
        return resolve_object(store_root, digest, len(payload))
    return resolve_object(store_root, digest, len(payload))


def resolve_manifest_dataset(
    repository_root: Path, manifest_path: Path, dataset_id: str,
) -> tuple[Path, dict[str, Any]]:
    """Resolve one locally archived dataset by ID and exact frozen bytes."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    matches = [item for item in manifest["datasets"] if item["id"] == dataset_id]
    if len(matches) != 1:
        raise LocalDataError(f"dataset ID absent or duplicated: {dataset_id}")
    item = matches[0]
    relative = item.get("local_file")
    if not relative:
        raise LocalDataError(f"dataset has no local file: {dataset_id}")
    part = Path(relative)
    if part.is_absolute() or ".." in part.parts:
        raise LocalDataError(f"unsafe dataset path: {relative}")
    path = repository_root / part
    if not path.resolve().is_relative_to(repository_root.resolve()) or path.is_symlink():
        raise LocalDataError(f"dataset path leaves local root: {dataset_id}")
    if not path.is_file():
        raise LocalDataError(f"dataset missing locally: {dataset_id}")
    if path.stat().st_size != item["bytes"] or sha256_file(path) != item["sha256"]:
        raise LocalDataError(f"dataset revised: {dataset_id}")
    return path, item
