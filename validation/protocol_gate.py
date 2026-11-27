"""Prospective gate for new JSON protocols; never edits historical protocols."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from validation.temporal import TemporalIssue, validate_document


ROOT = Path(__file__).resolve().parents[1]


def _read(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"object required: {path}")
    return value


def validate_new_protocol(protocol: dict[str, Any], sidecar: dict[str, Any]) -> list[TemporalIssue]:
    protocol_schema = _read(ROOT / "governance" / "protocol.schema.json")
    sidecar_schema = _read(ROOT / "validation" / "temporal_sidecar.schema.json")
    Draft202012Validator(protocol_schema, format_checker=FormatChecker()).validate(protocol)
    Draft202012Validator(sidecar_schema, format_checker=FormatChecker()).validate(sidecar)
    issues = []
    if protocol["protocol_id"] != sidecar["protocol_id"]:
        issues.append(TemporalIssue("PROTOCOL_ID_MISMATCH", "protocol_id", "sidecar identifies another protocol"))
    issues.extend(validate_document(sidecar))
    return issues


def scan_new_protocols(directory: Path = ROOT / "governance" / "protocols") -> int:
    """Require and validate a temporal sidecar for every new protocol record."""
    protocols = sorted(path for path in directory.glob("*.json") if not path.name.endswith(".temporal.json"))
    sidecars = sorted(directory.glob("*.temporal.json"))
    for sidecar in sidecars:
        if not (directory / sidecar.name.replace(".temporal.json", ".json")).is_file():
            raise ValueError(f"orphan temporal sidecar: {sidecar}")
    for path in protocols:
        sidecar = path.with_name(f"{path.stem}.temporal.json")
        if not sidecar.is_file():
            raise ValueError(f"temporal sidecar missing: {path}")
        issues = validate_new_protocol(_read(path), _read(sidecar))
        if issues:
            summary = "; ".join(f"{issue.code} at {issue.path}" for issue in issues)
            raise ValueError(f"temporal gate failed for {path}: {summary}")
    return len(protocols)


if __name__ == "__main__":
    print(f"new protocols validated: {scan_new_protocols()}")
