"""Synthetic temporal contracts; no historical market observations."""

from __future__ import annotations

import copy
import json
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from validation.protocol_gate import scan_new_protocols, validate_new_protocol
from validation.temporal import compare_points, validate_case, validate_document


def valid_case() -> dict:
    return {
        "case_id": "ARTIFICIAL",
        "decision_at": "2025-01-06T16:00:00-05:00",
        "information_cutoff_at": "2025-01-06T16:00:00-05:00",
        "outcome_start_at": "2025-01-06T16:00:01-05:00",
        "outcome_end_at": "2025-01-13T16:00:00-05:00",
        "features": [{
            "name": "past close",
            "observed_through_at": "2025-01-03T16:00:00-05:00",
            "published_at": "2025-01-03T16:00:01-05:00",
            "acquired_at": "2025-01-03T16:00:02-05:00",
            "available_at": "2025-01-03T16:00:02-05:00",
        }],
        "training_labels": [{
            "name": "matured label",
            "outcome_end_at": "2025-01-02T16:00:00-05:00",
            "available_at": "2025-01-03T08:00:00-05:00",
        }],
        "order_sealed_at": "2025-01-06T16:00:00-05:00",
        "execution_at": "2025-01-07T09:30:00-05:00",
        "settlement_at": "2025-01-08T16:00:00-05:00",
        "cash_flows": [{
            "name": "known distribution",
            "ex_date_at": "2025-01-03T00:00:00-05:00",
            "credited_at": "2025-01-03T00:00:00-05:00",
            "amount_available_at": "2025-01-02T16:00:00-05:00",
            "state_treatment": "SETTLED_CASH",
        }],
    }


def codes(case: dict) -> set[str]:
    return {issue.code for issue in validate_case(case)}


def test_valid_temporal_case() -> None:
    assert not validate_case(valid_case())


def test_future_feature_is_rejected() -> None:
    case = valid_case()
    case["features"][0]["available_at"] = "2025-01-07T09:30:00-05:00"
    assert "FEATURE_AFTER_CUTOFF" in codes(case)


def test_publication_and_acquisition_lag_are_checked() -> None:
    case = valid_case()
    case["features"][0]["published_at"] = "2025-01-07T09:30:00-05:00"
    assert "FEATURE_AVAILABLE_BEFORE_PUBLICATION" in codes(case)
    case = valid_case()
    case["features"][0]["acquired_at"] = "2025-01-07T09:30:00-05:00"
    assert "FEATURE_AVAILABLE_BEFORE_ACQUISITION" in codes(case)


def test_outcome_must_begin_after_decision() -> None:
    case = valid_case()
    case["outcome_start_at"] = case["decision_at"]
    assert "OUTCOME_NOT_FUTURE" in codes(case)


def test_training_label_must_mature_before_decision() -> None:
    case = valid_case()
    case["training_labels"][0]["outcome_end_at"] = "2025-01-07T16:00:00-05:00"
    assert "TRAINING_LABEL_OVERLAPS_DECISION" in codes(case)


def test_execution_order_is_strict() -> None:
    case = valid_case()
    case["execution_at"] = "2025-01-06T15:59:00-05:00"
    assert "EXECUTION_NOT_AFTER_DECISION" in codes(case)


def test_future_distribution_cannot_enter_current_state() -> None:
    case = valid_case()
    flow = case["cash_flows"][0]
    flow["ex_date_at"] = "2025-01-07T00:00:00-05:00"
    flow["credited_at"] = "2025-01-07T00:00:00-05:00"
    assert "FUTURE_CASH_FLOW_IN_STATE" in codes(case)
    assert "UNCREDITED_CASH_FLOW_IN_STATE" in codes(case)


def test_known_receivable_can_precede_cash_credit() -> None:
    case = valid_case()
    flow = case["cash_flows"][0]
    flow["credited_at"] = "2025-01-07T09:30:00-05:00"
    flow["state_treatment"] = "KNOWN_RECEIVABLE"
    assert not validate_case(case)
    flow["state_treatment"] = "SETTLED_CASH"
    assert "UNCREDITED_CASH_FLOW_IN_STATE" in codes(case)


def test_unknown_receivable_must_be_excluded() -> None:
    case = valid_case()
    flow = case["cash_flows"][0]
    flow["credited_at"] = None
    flow["amount_available_at"] = None
    flow["state_treatment"] = "EXCLUDED"
    assert not validate_case(case)
    flow["state_treatment"] = "KNOWN_RECEIVABLE"
    assert "UNKNOWN_CASH_AMOUNT_IN_STATE" in codes(case)


def test_naive_timestamp_is_rejected() -> None:
    case = valid_case()
    case["decision_at"] = "2025-01-06T16:00:00"
    assert "NAIVE_TIMESTAMP" in codes(case)


def test_date_precision_does_not_invent_intraday_order() -> None:
    at_eight = datetime(2025, 1, 6, 8, tzinfo=timezone.utc)
    assert compare_points(at_eight, date(2025, 1, 6), strict=True) is None
    assert compare_points(date(2025, 1, 3), at_eight, strict=True) is True


def test_cases_must_have_strictly_increasing_decisions() -> None:
    case = valid_case()
    assert "NON_CHRONOLOGICAL_CASES" in {
        issue.code for issue in validate_document({"cases": [case, copy.deepcopy(case)]})
    }


def test_new_protocol_gate_uses_common_validator(tmp_path: Path) -> None:
    protocol = {
        "schema_version": "1.0", "protocol_id": "SYNTHETIC-ONLY", "version": "1",
        "study": "SEQUENTIAL_FINANCIAL_DECISIONS", "title": "Artificial gate fixture",
        "question": "Can temporal leakage be detected?", "registration_timing": "PRE_RESULT_LOCKED",
        "scientific_status": "DRAFT", "decision_unit": "artificial step",
        "temporal_contract": {
            "decision_time": "close", "information_cutoff": "close",
            "outcome_start": "strictly after close", "outcome_end": "next close",
            "split_or_holdout_rule": "artificial inputs only",
        },
        "inputs": [{
            "source_id": "ARTIFICIAL", "manifest_ref": "in-memory fixture",
            "fingerprint": None, "availability_at_decision": "known before close",
        }],
        "comparators": [], "primary_outcome": "artificial verdict",
        "decision_rule": "reject future feature", "stop_rules": ["stop on leakage"],
        "interpretation_limits": ["no empirical claim"],
        "provenance": {"frozen_at_utc": None, "git_commit": None, "sha256": None, "supersedes": []},
    }
    sidecar = {"schema_version": "1.0", "protocol_id": "SYNTHETIC-ONLY", "cases": [valid_case()]}
    assert validate_new_protocol(protocol, sidecar) == []
    protocol_path = tmp_path / "synthetic.json"
    sidecar_path = tmp_path / "synthetic.temporal.json"
    protocol_path.write_text(json.dumps(protocol), encoding="utf-8")
    sidecar_path.write_text(json.dumps(sidecar), encoding="utf-8")
    assert scan_new_protocols(tmp_path) == 1
    sidecar_path.unlink()
    with pytest.raises(ValueError, match="temporal sidecar missing"):
        scan_new_protocols(tmp_path)
    invalid = copy.deepcopy(sidecar)
    invalid["cases"][0]["features"][0]["available_at"] = "2025-01-07T09:30:00-05:00"
    assert "FEATURE_AFTER_CUTOFF" in {issue.code for issue in validate_new_protocol(protocol, invalid)}
    invalid["protocol_id"] = "OTHER"
    assert "PROTOCOL_ID_MISMATCH" in {issue.code for issue in validate_new_protocol(protocol, invalid)}
