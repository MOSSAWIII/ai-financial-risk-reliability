#!/usr/bin/env python3
"""Prespecified, synthetic G4 structural lab; no empirical data or future-path foresight."""

from __future__ import annotations

import argparse
import json
import math
import subprocess
from functools import lru_cache
from pathlib import Path

from g4_transition_builder import ControlledState, apply_controlled_transition, feasible_actions, turnover


ROOT = Path(__file__).resolve().parents[2]
ASSETS = ("SPY", "IEF", "GLD", "BIL")
REGIMES = ("ON", "OFF")
GROSS = {
    "ON": (1.04, 1.00, 1.00, 1.0005),
    "OFF": (0.94, 1.02, 1.01, 1.0005),
}
TRANSITION = {
    "ON": (("ON", 0.65), ("OFF", 0.35)),
    "OFF": (("ON", 0.35), ("OFF", 0.65)),
}
INITIAL_WEIGHTS = (0.25, 0.25, 0.25, 0.25)
INITIAL_BUDGET = 0.50
HORIZON = 3
COST_BPS = 10.0
PER_DECISION_CAP = 0.25
TIE_TOLERANCE = 1e-14


def actions(weights: tuple[float, ...], budget: float) -> tuple[tuple[float, ...], ...]:
    """A hold remains feasible after drift even if inherited weights leave the grid."""
    admissible = set(feasible_actions(weights, budget, PER_DECISION_CAP))
    admissible.add(weights)
    for target in admissible:
        if turnover(weights, target) > min(budget, PER_DECISION_CAP) + 1e-12:
            raise ValueError("candidate exceeds turnover budget")
    return tuple(sorted(admissible))


class Laboratory:
    def __init__(self, horizon: int = HORIZON) -> None:
        if horizon < 1:
            raise ValueError("horizon must be positive")
        self.horizon = horizon

    def continuation(
        self, step: int, weights: tuple[float, ...], budget: float,
        regime: str, target: tuple[float, ...], *, dynamic: bool,
    ) -> float:
        total = 0.0
        for next_regime, probability in TRANSITION[regime]:
            state = ControlledState(weights, budget)
            following, diagnostics = apply_controlled_transition(
                state, target, GROSS[next_regime], COST_BPS, PER_DECISION_CAP,
            )
            remaining = (
                self.dynamic_value(step + 1, following.inherited_weights, following.remaining_turnover_budget, next_regime)
                if dynamic else 0.0
            )
            total += probability * (math.log(diagnostics["net_growth"]) + remaining)
        return total

    def choose(
        self, step: int, weights: tuple[float, ...], budget: float,
        regime: str, *, dynamic: bool,
    ) -> tuple[tuple[float, ...], float]:
        best_action: tuple[float, ...] | None = None
        best_value = -math.inf
        for target in actions(weights, budget):
            value = self.continuation(step, weights, budget, regime, target, dynamic=dynamic)
            if value > best_value + TIE_TOLERANCE:
                best_action, best_value = target, value
        if best_action is None:
            raise ValueError("no action available")
        return best_action, best_value

    @lru_cache(maxsize=None)
    def dynamic_value(self, step: int, weights: tuple[float, ...], budget: float, regime: str) -> float:
        if step == self.horizon:
            return 0.0
        return self.choose(step, weights, budget, regime, dynamic=True)[1]

    @lru_cache(maxsize=None)
    def myopic_value(self, step: int, weights: tuple[float, ...], budget: float, regime: str) -> float:
        if step == self.horizon:
            return 0.0
        target, _ = self.choose(step, weights, budget, regime, dynamic=False)
        total = 0.0
        for next_regime, probability in TRANSITION[regime]:
            following, diagnostics = apply_controlled_transition(
                ControlledState(weights, budget), target, GROSS[next_regime], COST_BPS, PER_DECISION_CAP,
            )
            total += probability * (
                math.log(diagnostics["net_growth"])
                + self.myopic_value(step + 1, following.inherited_weights, following.remaining_turnover_budget, next_regime)
            )
        return total


def evaluate() -> dict:
    lab = Laboratory()
    dynamic_action, dynamic = lab.choose(0, INITIAL_WEIGHTS, INITIAL_BUDGET, "ON", dynamic=True)
    myopic_action, _ = lab.choose(0, INITIAL_WEIGHTS, INITIAL_BUDGET, "ON", dynamic=False)
    myopic = lab.myopic_value(0, INITIAL_WEIGHTS, INITIAL_BUDGET, "ON")
    one = Laboratory(1)
    horizon_one_gap = one.dynamic_value(0, INITIAL_WEIGHTS, INITIAL_BUDGET, "ON") - one.myopic_value(0, INITIAL_WEIGHTS, INITIAL_BUDGET, "ON")
    zero = Laboratory()
    zero_budget_gap = zero.dynamic_value(0, INITIAL_WEIGHTS, 0.0, "ON") - zero.myopic_value(0, INITIAL_WEIGHTS, 0.0, "ON")
    gap = dynamic - myopic
    controls_pass = abs(horizon_one_gap) <= 1e-12 and abs(zero_budget_gap) <= 1e-12 and gap >= -1e-10
    verdict = (
        "INCONCLUSIVE" if not controls_pass else
        "POSITIVE" if gap > 1e-10 else
        "NEGATIVE" if abs(gap) <= 1e-10 else "INCONCLUSIVE"
    )
    return {
        "schema_version": "g4-oracle-myopic-synthetic-1.0",
        "protocol_id": "G4-STRUCTURAL-ORACLE-MYOPIC-001",
        "kind": "SYNTHETIC_STRUCTURAL",
        "assets_are_fictitious": True,
        "historical_market_data_used": False,
        "historical_policy_comparison_performed": False,
        "rl_training_performed": False,
        "horizon": HORIZON,
        "initial_regime": "ON",
        "initial_weights": INITIAL_WEIGHTS,
        "initial_remaining_budget": INITIAL_BUDGET,
        "dynamic_initial_action": dynamic_action,
        "myopic_initial_action": myopic_action,
        "dynamic_expected_log_wealth": dynamic,
        "myopic_expected_log_wealth": myopic,
        "primary_gap": gap,
        "horizon_one_gap": horizon_one_gap,
        "zero_budget_gap": zero_budget_gap,
        "controls_pass": controls_pass,
        "verdict": verdict,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() or output.is_relative_to(ROOT):
        raise SystemExit("output must be a new file outside the repository")
    status = subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT).decode().strip()
    if status:
        raise SystemExit("lab requires a clean committed worktree")
    report = evaluate()
    if report != evaluate():
        raise SystemExit("determinism control failed")
    report["source_commit"] = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"verdict": report["verdict"], "gap": report["primary_gap"], "output": str(output)}, sort_keys=True))
    return 0 if report["controls_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
