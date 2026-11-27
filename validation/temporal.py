"""Shared point-in-time invariants; no market data or protocol-specific logic."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any


@dataclass(frozen=True)
class TemporalIssue:
    code: str
    path: str
    detail: str


def compare_points(before: date | datetime, after: date | datetime, *, strict: bool) -> bool | None:
    """Compare observed date/instant precision; None means same-day ambiguity."""
    if isinstance(before, datetime) and isinstance(after, datetime):
        if before.utcoffset() is None or after.utcoffset() is None:
            return None
        return before < after if strict else before <= after
    if not isinstance(before, datetime) and not isinstance(after, datetime):
        return before < after if strict else before <= after
    before_day = before.date() if isinstance(before, datetime) else before
    after_day = after.date() if isinstance(after, datetime) else after
    if before_day == after_day:
        return None
    return before_day < after_day


def _instant(value: Any, path: str, issues: list[TemporalIssue]) -> datetime | None:
    if not isinstance(value, str):
        issues.append(TemporalIssue("INVALID_TIMESTAMP", path, "timestamp string required"))
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        issues.append(TemporalIssue("INVALID_TIMESTAMP", path, "ISO 8601 timestamp required"))
        return None
    if parsed.utcoffset() is None:
        issues.append(TemporalIssue("NAIVE_TIMESTAMP", path, "explicit UTC offset required"))
        return None
    return parsed


def validate_case(case: dict[str, Any], prefix: str = "case") -> list[TemporalIssue]:
    """Check a concrete future protocol timeline without inferring missing times."""
    issues: list[TemporalIssue] = []

    def point(key: str) -> datetime | None:
        return _instant(case.get(key), f"{prefix}.{key}", issues)

    def ordered(
        first: datetime | None, second: datetime | None, code: str, path: str,
        *, strict: bool,
    ) -> None:
        if first is not None and second is not None and compare_points(first, second, strict=strict) is not True:
            relation = "<" if strict else "<="
            issues.append(TemporalIssue(code, path, f"required order: first {relation} second"))

    decision = point("decision_at")
    cutoff = point("information_cutoff_at")
    outcome_start = point("outcome_start_at")
    outcome_end = point("outcome_end_at")
    ordered(cutoff, decision, "CUTOFF_AFTER_DECISION", prefix, strict=False)
    ordered(decision, outcome_start, "OUTCOME_NOT_FUTURE", prefix, strict=True)
    ordered(outcome_start, outcome_end, "OUTCOME_END_BEFORE_START", prefix, strict=False)

    for index, feature in enumerate(case.get("features", [])):
        path = f"{prefix}.features[{index}]"
        observed = _instant(feature.get("observed_through_at"), f"{path}.observed_through_at", issues)
        published = _instant(feature.get("published_at"), f"{path}.published_at", issues)
        acquired = _instant(feature.get("acquired_at"), f"{path}.acquired_at", issues)
        available = _instant(feature.get("available_at"), f"{path}.available_at", issues)
        ordered(observed, published, "FEATURE_PUBLISHED_BEFORE_OBSERVATION", path, strict=False)
        ordered(published, available, "FEATURE_AVAILABLE_BEFORE_PUBLICATION", path, strict=False)
        ordered(acquired, available, "FEATURE_AVAILABLE_BEFORE_ACQUISITION", path, strict=False)
        ordered(available, cutoff, "FEATURE_AFTER_CUTOFF", path, strict=False)

    for index, label in enumerate(case.get("training_labels", [])):
        path = f"{prefix}.training_labels[{index}]"
        end = _instant(label.get("outcome_end_at"), f"{path}.outcome_end_at", issues)
        available = _instant(label.get("available_at"), f"{path}.available_at", issues)
        ordered(end, available, "LABEL_AVAILABLE_BEFORE_MATURITY", path, strict=False)
        ordered(available, cutoff, "LABEL_AFTER_CUTOFF", path, strict=False)
        ordered(end, decision, "TRAINING_LABEL_OVERLAPS_DECISION", path, strict=True)

    execution_fields = ("order_sealed_at", "execution_at", "settlement_at")
    present = [key in case for key in execution_fields]
    if any(present) and not all(present):
        issues.append(TemporalIssue("INCOMPLETE_EXECUTION_TIMELINE", prefix, "seal, execution and settlement must be declared together"))
    elif all(present):
        sealed = point("order_sealed_at")
        execution = point("execution_at")
        settlement = point("settlement_at")
        ordered(sealed, decision, "ORDER_SEALED_AFTER_DECISION", prefix, strict=False)
        ordered(decision, execution, "EXECUTION_NOT_AFTER_DECISION", prefix, strict=True)
        ordered(execution, settlement, "SETTLEMENT_NOT_AFTER_EXECUTION", prefix, strict=True)

    for index, flow in enumerate(case.get("cash_flows", [])):
        path = f"{prefix}.cash_flows[{index}]"
        ex_date = _instant(flow.get("ex_date_at"), f"{path}.ex_date_at", issues)
        credited = (
            _instant(flow["credited_at"], f"{path}.credited_at", issues)
            if flow.get("credited_at") is not None else None
        )
        amount_available = (
            _instant(flow["amount_available_at"], f"{path}.amount_available_at", issues)
            if flow.get("amount_available_at") is not None else None
        )
        ordered(ex_date, credited, "CASH_CREDIT_BEFORE_EX_DATE", path, strict=False)
        treatment = flow.get("state_treatment")
        if treatment in {"KNOWN_RECEIVABLE", "SETTLED_CASH"}:
            ordered(ex_date, cutoff, "FUTURE_CASH_FLOW_IN_STATE", path, strict=False)
            if amount_available is None:
                issues.append(TemporalIssue("UNKNOWN_CASH_AMOUNT_IN_STATE", path, "included amount requires availability timestamp"))
            ordered(amount_available, cutoff, "UNKNOWN_CASH_AMOUNT_IN_STATE", path, strict=False)
        if treatment == "SETTLED_CASH":
            if credited is None:
                issues.append(TemporalIssue("MISSING_CASH_CREDIT", path, "settled cash requires a credit timestamp"))
            ordered(credited, cutoff, "UNCREDITED_CASH_FLOW_IN_STATE", path, strict=False)

    return issues


def validate_document(document: dict[str, Any]) -> list[TemporalIssue]:
    issues: list[TemporalIssue] = []
    previous: datetime | None = None
    for index, case in enumerate(document.get("cases", [])):
        prefix = f"cases[{index}]"
        issues.extend(validate_case(case, prefix))
        current = _instant(case.get("decision_at"), f"{prefix}.decision_at", [])
        if previous is not None and current is not None and current <= previous:
            issues.append(TemporalIssue("NON_CHRONOLOGICAL_CASES", prefix, "decision instants must increase strictly"))
        if current is not None:
            previous = current
    return issues
