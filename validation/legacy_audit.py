#!/usr/bin/env python3
"""Read-only retrospective temporal audit of frozen artifacts, not experiments."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from validation.temporal import compare_points


OUTPUT = ROOT / "validation" / "audits" / "legacy_temporal_2026-11-27.json"
G4_COMMIT = "ce73b12aa06012c99e2eeae20e5d72cf17c70033"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def audit_c2_grid(relative: str, expected_rows: int, *, blocked: bool) -> dict[str, Any]:
    grid = rows(ROOT / relative)
    require(len(grid) == expected_rows, f"{relative}: row count changed")
    previous: datetime | None = None
    date_order_pass = 0
    intraday_unknown = 0
    for row in grid:
        close = date.fromisoformat(row["close_reference"])
        decision = datetime.fromisoformat(row["decision_at"])
        opening = date.fromisoformat(row["open_candidate"])
        settlement = date.fromisoformat(row["settlement_candidate"])
        require(decision.utcoffset() is not None, f"{relative}: naive decision")
        require(decision.hour == 8 and decision.minute == 0, f"{relative}: decision clock differs")
        require(compare_points(close, decision, strict=True) is True, f"{relative}: close not before decision")
        require(decision.date() == opening, f"{relative}: decision/open dates differ")
        require(compare_points(opening, settlement, strict=True) is True, f"{relative}: settlement not later")
        require(previous is None or previous < decision, f"{relative}: nonchronological decisions")
        previous = decision
        date_order_pass += 1
        if compare_points(decision, opening, strict=True) is None:
            intraday_unknown += 1
    require(intraday_unknown == expected_rows, f"{relative}: unexpected timestamp precision")
    extra: dict[str, Any] = {}
    if blocked:
        flagged = [row for row in grid if row["documentary_status"] == "DOCUMENTARY_BLOCK"]
        require(len(flagged) == 1, "second episode must have one documentary block row")
        require(flagged[0]["cycle"] == "47" and flagged[0]["open_candidate"] == "2026-04-20", "documentary block moved")
        extra = {"blocking_cycle": 47, "blocking_date": "2026-04-20"}
    else:
        proxy_rows = sum(
            row["close_point_in_time_status"] == "MARKET_OBSERVABLE_PROXY_NOT_ARCHIVED_PIT"
            for row in grid
        )
        extra = {"close_proxy_not_archived_pit_rows": proxy_rows}
    return {
        "source": relative,
        "status": "PARTIAL_ORDER_ONLY",
        "rows": expected_rows,
        "date_order_pass": date_order_pass,
        "intraday_open_order_unverifiable": intraday_unknown,
        "limits": [
            "The grid gives an open date but no open timestamp; same-day order cannot be proven from this CSV alone.",
            "Historical vendor availability at the decision time is not established by date order.",
        ],
        **extra,
    }


def audit_g3_outputs() -> dict[str, Any]:
    estimates_path = "RL/results/g3_learning_value/model_estimates.csv"
    decisions_path = "RL/results/g3_learning_value/policy_decisions.csv"
    estimates = rows(ROOT / estimates_path)
    decisions = rows(ROOT / decisions_path)
    require(len(estimates) == 46 and len(decisions) == 138, "G3A row counts differ")
    estimate_dates: set[date] = set()
    for row in estimates:
        decision = date.fromisoformat(row["date"])
        training_end = date.fromisoformat(row["latest_training_outcome"])
        require(compare_points(training_end, decision, strict=True) is True, "G3A training outcome overlaps decision")
        estimate_dates.add(decision)
    for row in decisions:
        decision = date.fromisoformat(row["date"])
        next_close = date.fromisoformat(row["next_close"])
        require(compare_points(decision, next_close, strict=True) is True, "G3A outcome does not follow decision")
        require(decision in estimate_dates, "G3A decision lacks an estimate row")
    return {
        "sources": [estimates_path, decisions_path],
        "status": "PASS_OUTPUT_CHRONOLOGY_ONLY",
        "training_rows_checked": len(estimates),
        "policy_rows_checked": len(decisions),
        "limits": [
            "Published CSV chronology does not independently reconstruct the training samples or prove raw-source point-in-time availability.",
            "This audit does not rerun G3A or change its scientific conclusion.",
        ],
    }


def audit_forecast_declaration() -> dict[str, Any]:
    relative = "docs/PROTOCOLE_RECONNAISSANCE_RISQUE_SOUS_ESTIMATION.md"
    source = (ROOT / relative).read_text(encoding="utf-8")
    require("cinq séances futures" in source and "RV5_t" in source, "forecast maturity declaration absent")
    require("exploratoire" in source.lower(), "forecast exploratory limit absent")
    return {
        "source": relative,
        "status": "DECLARATION_ONLY",
        "declared_rule": "A forecast error at t matures after five future sessions; future RV5 and episode labels cannot enter a signal at t.",
        "limits": [
            "No per-origin feature-availability table is part of this audit.",
            "The already examined 2016-2019 period is not turned into a fresh holdout.",
        ],
    }


def audit_g4_declaration() -> dict[str, Any]:
    relative = "RL/configs/g4_transition_protocol.json"
    protocol = json.loads((ROOT / relative).read_text(encoding="utf-8"))
    require(protocol["information_cutoff"] == "DECISION_CLOSE_INCLUSIVE", "G4 cutoff declaration changed")
    require(protocol["outcome_interval"] == "AFTER_DECISION_CLOSE_THROUGH_NEXT_DECISION_CLOSE", "G4 outcome declaration changed")
    require("future_price_shocks_do_not_change_past_states" in protocol["anti_leakage_invariants"], "G4 shock invariant absent")
    report = json.loads((ROOT / "RL/results/g4_problem_redesign/transition_build_report.json").read_text(encoding="utf-8"))
    require(report["rows"] == 959 and report["performance_comparison_performed"] is False, "G4 report scope changed")
    return {
        "source": relative,
        "status": "DECLARATION_AND_FROZEN_REPORT_ONLY",
        "transition_rows_reported": 959,
        "limits": [
            "The 959-row JSONL is excluded from Git and not available here for a per-transition retrospective audit.",
            "The recorded synthetic causal tests and independent CI runs remain historical evidence, not tests rerun by this audit.",
        ],
    }


def build_report() -> dict[str, Any]:
    return {
        "schema_version": "legacy-temporal-audit-1.0",
        "audit_date": "2026-11-27",
        "frozen_source_commit": G4_COMMIT,
        "historical_protocols_modified": False,
        "experiments_reexecuted": False,
        "method": "Read frozen CSV, JSON and protocol text; apply shared temporal comparisons only where timestamp precision permits.",
        "checks": {
            "c2_2024_2025": audit_c2_grid("RL/docs/grille_documentaire_c2_2024_2025.csv", 52, blocked=False),
            "c2_2025_2026": audit_c2_grid("RL/docs/grille_documentaire_c2_2025_2026.csv", 52, blocked=True),
            "g3a_outputs": audit_g3_outputs(),
            "forecast_alert_protocol": audit_forecast_declaration(),
            "g4_2_transition_protocol": audit_g4_declaration(),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Create the dated audit, never overwrite")
    args = parser.parse_args()
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT / "ci"))
    from pr_fast import check_frozen, deny_network

    check_frozen()
    deny_network()
    report = build_report()
    rendered = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.write:
        require(not OUTPUT.exists(), "refusing to overwrite an existing audit")
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(rendered, encoding="utf-8", newline="\n")
    else:
        require(OUTPUT.is_file() and OUTPUT.read_text(encoding="utf-8") == rendered, "legacy audit differs from its frozen report")
    print(json.dumps({name: check["status"] for name, check in report["checks"].items()}, sort_keys=True))


if __name__ == "__main__":
    main()
