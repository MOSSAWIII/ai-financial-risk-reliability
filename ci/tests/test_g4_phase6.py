"""Artificial contract tests; does not run the registered three-step experiment."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ci"))
sys.path.insert(0, str(ROOT / "RL" / "scripts"))
from g4_reproduction_gate import validate_rows
from g4_oracle_myopic_lab import Laboratory, INITIAL_WEIGHTS, actions


def artificial_row(decision: str, outcome: str) -> dict:
    assets = ("SPY", "IEF", "GLD", "BIL")
    return {
        "decision_date": decision, "outcome_end_date": outcome,
        "information_cutoff": decision, "history_start_52w": "2024-01-01",
        "features": {asset: {
            "log_return_1w": 0.0, "log_return_4w": 0.0,
            "log_return_13w": 0.0, "volatility_13w_annualized": 0.0,
            "volatility_52w_annualized": 0.0,
        } for asset in assets},
        "covariance_52w_annualized": {
            asset: {other: 0.0 for other in assets} for asset in assets
        },
        "outcome_gross_returns": {asset: 1.0 for asset in assets},
    }


def test_g4_row_audit_rejects_temporal_leakage() -> None:
    rows = [artificial_row("2025-01-03", "2025-01-10"), artificial_row("2025-01-10", "2025-01-17")]
    expected = {"rows": 2, "first_decision": "2025-01-03", "last_decision": "2025-01-10"}
    assert validate_rows(rows, expected, "2025-01-17")["rows_checked"] == 2
    leaked = copy.deepcopy(rows)
    leaked[0]["information_cutoff"] = "2025-01-10"
    with pytest.raises(ValueError, match="temporal order"):
        validate_rows(leaked, expected, "2025-01-17")


def test_off_grid_hold_survives_exhausted_budget() -> None:
    inherited = (0.26, 0.24, 0.25, 0.25)
    assert actions(inherited, 0.0) == (inherited,)


def test_one_step_oracle_and_myopic_share_information() -> None:
    lab = Laboratory(1)
    dynamic = lab.dynamic_value(0, INITIAL_WEIGHTS, 0.5, "ON")
    myopic = lab.myopic_value(0, INITIAL_WEIGHTS, 0.5, "ON")
    assert abs(dynamic - myopic) <= 1e-12
