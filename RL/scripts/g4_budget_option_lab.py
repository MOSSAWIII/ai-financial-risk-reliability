#!/usr/bin/env python3
"""Prespecified two-decision synthetic G4 budget-option experiment."""

from __future__ import annotations

import argparse
import json
import math
import subprocess
from pathlib import Path

from g4_transition_builder import ControlledState, apply_controlled_transition, feasible_actions, turnover


ROOT = Path(__file__).resolve().parents[2]
PROTOCOL_ID = "G4-BUDGET-OPTION-SYNTHETIC-002"
INITIAL_WEIGHTS = (0.0, 0.0, 0.0, 1.0)
PRIMARY_BUDGET = 0.25
PER_DECISION_CAP = 0.25
COST_BPS = 10.0
TIE_TOLERANCE = 1e-14
ZERO_TOLERANCE = 1e-10
MATERIAL_GAP = 0.01
FIRST_GROSS = (1.02, 1.0, 1.0, 1.0)
SECOND_GROSS = {
    "IEF_WIN": (1.0, 1.5, 1.0, 1.0),
    "GLD_WIN": (1.0, 1.0, 1.5, 1.0),
}
SIGNAL_PROBABILITY = {"IEF_WIN": 0.5, "GLD_WIN": 0.5}


def actions(weights: tuple[float, ...], budget: float) -> tuple[tuple[float, ...], ...]:
    """Use the historical grid plus exact no-transaction hold after drift."""
    options = set(feasible_actions(weights, budget, PER_DECISION_CAP))
    options.add(weights)
    for target in options:
        if turnover(weights, target) > min(budget, PER_DECISION_CAP) + 1e-12:
            raise ValueError("infeasible action returned")
    return tuple(sorted(options))


def step(state: ControlledState, action: tuple[float, ...], gross: tuple[float, ...]):
    following, diagnostics = apply_controlled_transition(
        state, action, gross, COST_BPS, PER_DECISION_CAP,
    )
    return following, math.log(diagnostics["net_growth"])


def choose(options: tuple[tuple[float, ...], ...], score):
    best_action = None
    best_score = -math.inf
    for action in options:
        value = score(action)
        if value > best_score + TIE_TOLERANCE:
            best_action, best_score = action, value
    if best_action is None:
        raise ValueError("empty feasible action set")
    return best_action, best_score


def second_decision(state: ControlledState, gross: tuple[float, ...]):
    return choose(actions(state.inherited_weights, state.remaining_turnover_budget), lambda action: step(state, action, gross)[1])


def evaluate(*, budget: float = PRIMARY_BUDGET, second_gross=SECOND_GROSS, horizon: int = 2) -> dict:
    if horizon not in (1, 2):
        raise ValueError("only the preregistered one- and two-decision cases are defined")
    if set(second_gross) != set(SIGNAL_PROBABILITY):
        raise ValueError("incomplete signal model")
    initial = ControlledState(INITIAL_WEIGHTS, budget)
    initial_options = actions(initial.inherited_weights, initial.remaining_turnover_budget)

    def immediate(action):
        return step(initial, action, FIRST_GROSS)[1]

    def total(action):
        following, first_log = step(initial, action, FIRST_GROSS)
        if horizon == 1:
            return first_log
        return first_log + sum(
            SIGNAL_PROBABILITY[signal] * second_decision(following, second_gross[signal])[1]
            for signal in SIGNAL_PROBABILITY
        )

    oracle_action, oracle_value = choose(initial_options, total)
    myopic_action, _ = choose(initial_options, immediate)
    myopic_value = total(myopic_action)
    oracle_state, _ = step(initial, oracle_action, FIRST_GROSS)
    myopic_state, _ = step(initial, myopic_action, FIRST_GROSS)
    return {
        "oracle_initial_action": oracle_action,
        "myopic_initial_action": myopic_action,
        "oracle_expected_log_wealth": oracle_value,
        "myopic_expected_log_wealth": myopic_value,
        "gap": oracle_value - myopic_value,
        "oracle_second_actions": {
            signal: second_decision(oracle_state, second_gross[signal])[0]
            for signal in SIGNAL_PROBABILITY
        } if horizon == 2 else {},
        "myopic_second_actions": {
            signal: second_decision(myopic_state, second_gross[signal])[0]
            for signal in SIGNAL_PROBABILITY
        } if horizon == 2 else {},
    }


def experiment() -> dict:
    primary = evaluate()
    controls = {
        "horizon_one_gap": evaluate(horizon=1)["gap"],
        "zero_budget_gap": evaluate(budget=0.0)["gap"],
        "budget_0_50_gap": evaluate(budget=0.50)["gap"],
        "no_future_opportunity_gap": evaluate(
            second_gross={signal: (1.0, 1.0, 1.0, 1.0) for signal in SIGNAL_PROBABILITY},
        )["gap"],
    }
    controls_pass = all(math.isfinite(value) and abs(value) <= ZERO_TOLERANCE for value in controls.values())
    action_divergence = primary["oracle_initial_action"] != primary["myopic_initial_action"]
    if not controls_pass or not math.isfinite(primary["gap"]) or primary["gap"] < -ZERO_TOLERANCE:
        verdict = "INCONCLUSIVE"
    elif primary["gap"] > MATERIAL_GAP and action_divergence:
        verdict = "POSITIVE_MECHANISM"
    else:
        verdict = "NEGATIVE_NO_MATERIAL_GAP"
    return {
        "schema_version": "g4-budget-option-synthetic-1.0",
        "protocol_id": PROTOCOL_ID,
        "kind": "SYNTHETIC_STRUCTURAL",
        "historical_market_data_used": False,
        "historical_policy_comparison_performed": False,
        "rl_training_performed": False,
        "signal_probability": SIGNAL_PROBABILITY,
        "initial_weights": INITIAL_WEIGHTS,
        "initial_budget": PRIMARY_BUDGET,
        "cost_bps": COST_BPS,
        "primary": primary,
        "controls": controls,
        "controls_pass": controls_pass,
        "initial_actions_differ": action_divergence,
        "material_gap_threshold": MATERIAL_GAP,
        "verdict": verdict,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() or output.is_relative_to(ROOT):
        raise SystemExit("output must be a new file outside the repository")
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT).decode().strip():
        raise SystemExit("experiment requires a clean committed worktree")
    report = experiment()
    if report != experiment():
        raise SystemExit("determinism control failed")
    report["source_commit"] = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"verdict": report["verdict"], "gap": report["primary"]["gap"], "output": str(output)}, sort_keys=True))
    return 0 if report["controls_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
