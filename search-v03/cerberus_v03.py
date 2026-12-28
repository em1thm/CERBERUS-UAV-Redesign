"""CERBERUS v0.3 | Synthetic search with hidden environmental conditions.

Standard library only. This is a research simulation, not flight-control code.
All physical and sensing parameters are provisional assumptions.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence

GRID = 10
CELL_M = 2.0
TARGET_PRIOR = 0.08
OCCLUSION_PRIOR = 0.30
CLUTTER_PRIOR = 0.17
FLIGHT_POWER_W = 420.0
SENSOR_POWER_W = 10.0
SPEED_MPS = 2.0
OBSERVE_SECONDS = 4.0
RESERVE_WH = 3.0
CONFIRM_THRESHOLD = 0.90
MAX_VISITS_PER_CELL = 3
FIXED_LOOKS_PER_CELL = 2  # precommitted coverage baseline takes two looks per site
POLICIES = ("fixed", "probability", "information", "cerberus")

# Initial hypothesis parameters: coefficients turn unlike quantities into
# a common heuristic score. An ablation study must examine them.
VERIFICATION_WEIGHT = 0.25   # bits-equivalent per expected true confirmation
EXPLORATION_BONUS = 0.025   # bits-equivalent for never-observed cells

# State index: 4*person + 2*occluded + cluttered.
STATES = tuple((h, o, c) for h in (0, 1) for o in (0, 1) for c in (0, 1))
OUTCOMES = ((False, False), (False, True), (True, False), (True, True))
DIFFICULTIES = {"easy": (0.10, 0.05), "medium": (0.32, 0.17), "hard": (0.55, 0.32)}


@dataclass(frozen=True)
class Scenario:
    targets: tuple[bool, ...]
    occluded: tuple[bool, ...]
    cluttered: tuple[bool, ...]
    observation_seed: int


@dataclass(frozen=True)
class Action:
    cell: int
    cost_wh: float
    position: tuple[float, float]
    expected_ig_bits: float
    expected_correct_confirmations: float
    kind: str
    score: float


@dataclass
class TraceStep:
    policy: str
    step: int
    cell: int
    x_m: float
    y_m: float
    action_type: str
    rgb_positive: bool
    thermal_positive: bool
    prior_target_probability: float
    posterior_target_probability: float
    expected_ig_bits: float
    expected_correct_confirmations: float
    cumulative_energy_wh: float
    required_return_energy_wh: float
    actual_target_evaluation_only: bool


@dataclass
class Result:
    difficulty: str
    scenario_id: int
    policy: str
    actual_targets: int
    visited_unique_cells: int
    correct_confirmations: int
    false_confirmations: int
    recall: float
    correct_per_wh: float
    energy_wh: float
    actions: int
    brier: float
    safe_return: bool


def cell_target_prior(cell: int) -> float:
    """Public, deterministic contextual prior; not inferred from hidden target labels.

    Two illustrated priority zones are a scenario assumption for evaluating
    competing actions with different travel costs and possible information gains.
    """
    row, col = divmod(cell, GRID)
    if 2 <= row <= 4 and 5 <= col <= 8:
        return 0.22
    if 6 <= row <= 8 and 2 <= col <= 4:
        return 0.16
    return 0.052


def state_prior(cell: int | None = None) -> list[float]:
    """Deployment priors; independent of hidden scenario labels and difficulty."""
    p_target = TARGET_PRIOR if cell is None else cell_target_prior(cell)
    return [
        (p_target if h else 1 - p_target)
        * (OCCLUSION_PRIOR if occ else 1 - OCCLUSION_PRIOR)
        * (CLUTTER_PRIOR if hot else 1 - CLUTTER_PRIOR)
        for h, occ, hot in STATES
    ]


def state_target_probability(belief: Sequence[float]) -> float:
    return sum(belief[i] for i, (h, _, _) in enumerate(STATES) if h == 1)


def binary_entropy(p: float) -> float:
    return -p * math.log2(p) - (1 - p) * math.log2(1 - p) if 0 < p < 1 else 0.0


def sensor_rates(occluded: bool, cluttered: bool) -> tuple[tuple[float, float], tuple[float, float]]:
    """Assumed RGB and thermal (TPR,FPR), conditioned on LATENT conditions."""
    return ((0.45 if occluded else 0.85, 0.17 if cluttered else 0.10),
            (0.68 if occluded else 0.80, 0.20 if cluttered else 0.06))


def likelihood(outcome: tuple[bool, bool], state: tuple[int, int, int]) -> float:
    h, occ, hot = state
    total = 1.0
    for observed_positive, (tpr, fpr) in zip(outcome, sensor_rates(bool(occ), bool(hot))):
        p_positive = tpr if h else fpr
        total *= p_positive if observed_positive else (1 - p_positive)
    return total


LIKELIHOODS = tuple(tuple(likelihood(outcome, state) for state in STATES)
                    for outcome in OUTCOMES)


def posterior(belief: Sequence[float], outcome: tuple[bool, bool]) -> tuple[list[float], float]:
    probs = LIKELIHOODS[OUTCOMES.index(outcome)]
    joint = [p * l for p, l in zip(belief, probs)]
    normalizer = sum(joint)
    if normalizer <= 0:
        raise ArithmeticError("Impossible observation: zero predicted likelihood")
    return [v / normalizer for v in joint], normalizer


def action_information(belief: Sequence[float]) -> tuple[float, float]:
    """Expected target entropy reduction and expected TRUE confirmations on next look."""
    p = state_target_probability(belief)
    h_before = binary_entropy(p)
    expected_h = 0.0
    expected_true_confirmations = 0.0
    for outcome, lk in zip(OUTCOMES, LIKELIHOODS):
        joint = [s * x for s, x in zip(belief, lk)]
        prob_z = sum(joint)
        if prob_z <= 0:
            continue
        prob_target_given_z = sum(joint[i] for i in range(4, 8)) / prob_z
        expected_h += prob_z * binary_entropy(prob_target_given_z)
        if prob_target_given_z >= CONFIRM_THRESHOLD:
            # Joint probability that both the person is real and this
            # observation yields confirmation, not a confidence score.
            expected_true_confirmations += sum(joint[i] for i in range(4, 8))
    return max(0.0, h_before - expected_h), expected_true_confirmations


def xy(index: int) -> tuple[float, float]:
    return ((index % GRID + 0.5) * CELL_M,
            (index // GRID + 0.5) * CELL_M)


def dist(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def move_energy(metres: float) -> float:
    return FLIGHT_POWER_W * metres / SPEED_MPS / 3600.0


def observation_energy() -> float:
    return (FLIGHT_POWER_W + SENSOR_POWER_W) * OBSERVE_SECONDS / 3600.0


def lawnmower_order() -> list[int]:
    return [row * GRID + col for row in range(GRID)
            for col in (range(GRID) if row % 2 == 0 else range(GRID - 1, -1, -1))]


LAWN_INDEX = {cell: i for i, cell in enumerate(lawnmower_order())}


def select_action(policy: str, beliefs: Sequence[Sequence[float]],
                  visits: Sequence[int], location: tuple[float, float],
                  used_wh: float, budget_wh: float) -> Action | None:
    """No Scenario argument: inaccessible hidden truth cannot leak into decisions."""
    if policy not in POLICIES:
        raise ValueError(f"Unknown policy {policy}")
    choices = []
    for cell, belief in enumerate(beliefs):
        if visits[cell] >= MAX_VISITS_PER_CELL or state_target_probability(belief) >= CONFIRM_THRESHOLD:
            continue
        if policy == "fixed" and visits[cell] >= FIXED_LOOKS_PER_CELL:
            continue
        pos = xy(cell)
        cost = move_energy(dist(location, pos)) + observation_energy()
        return_cost = move_energy(dist(pos, (0.0, 0.0)))
        if used_wh + cost + return_cost + RESERVE_WH > budget_wh + 1e-12:
            continue
        ig, expected_true = action_information(belief)
        kind = "explore" if visits[cell] == 0 else "verify"
        if policy == "fixed":
            score = -LAWN_INDEX[cell]
        elif policy == "probability":
            score = state_target_probability(belief)
        elif policy == "information":
            score = ig
        else:
            bonus = EXPLORATION_BONUS if kind == "explore" else 0.0
            score = (ig + VERIFICATION_WEIGHT * expected_true + bonus) / cost
        choices.append((score, -cost, -cell, Action(cell, cost, pos, ig, expected_true, kind, score)))
    return max(choices, key=lambda v: (v[0], v[1], v[2]))[3] if choices else None


def make_scenario(seed: int, difficulty: str) -> Scenario:
    occ_chance, hot_chance = DIFFICULTIES[difficulty]
    rng = random.Random(seed)
    count = GRID * GRID
    return Scenario(tuple(rng.random() < cell_target_prior(cell) for cell in range(count)),
                    tuple(rng.random() < occ_chance for _ in range(count)),
                    tuple(rng.random() < hot_chance for _ in range(count)),
                    seed + 982_451_653)


def observe(scenario: Scenario, cell: int, nth_visit: int, channel: int) -> bool:
    """The world knows hidden conditions; the policy never sees this function's inputs."""
    event_seed = (scenario.observation_seed * 1_000_003 + cell * 100_003
                  + nth_visit * 101 + channel * 37)
    tpr, fpr = sensor_rates(scenario.occluded[cell], scenario.cluttered[cell])[channel]
    chance = tpr if scenario.targets[cell] else fpr
    return random.Random(event_seed).random() < chance


def run_search(scenario: Scenario, policy: str, budget_wh: float = 20.0,
               difficulty: str = "medium", scenario_id: int = 0,
               record_trace: bool = False, *, prior_map: Sequence[int] | None = None) -> tuple[Result, list[TraceStep]]:
    # Remap only the planner's starting beliefs. Observations stay in world coordinates.
    cells = range(GRID * GRID)
    if prior_map is None:
        prior_map = cells
    if sorted(prior_map) != list(cells):
        raise ValueError("prior_map must be a permutation of cell indices")
    belief = [state_prior(cell) for cell in prior_map]
    visits = [0] * (GRID * GRID)
    location, energy, actions = (0.0, 0.0), 0.0, 0
    trace: list[TraceStep] = []
    while True:
        action = select_action(policy, belief, visits, location, energy, budget_wh)
        if action is None:
            break
        cell = action.cell
        prior_target = state_target_probability(belief[cell])
        outcome = (observe(scenario, cell, visits[cell], 0),
                   observe(scenario, cell, visits[cell], 1))
        updated, _ = posterior(belief[cell], outcome)
        belief[cell] = updated
        energy += action.cost_wh
        location = action.position
        visits[cell] += 1
        actions += 1
        if record_trace:
            trace.append(TraceStep(
                policy, actions, cell, location[0], location[1], action.kind,
                outcome[0], outcome[1], prior_target,
                state_target_probability(belief[cell]), action.expected_ig_bits,
                action.expected_correct_confirmations, energy,
                move_energy(dist(location, (0.0, 0.0))), scenario.targets[cell]
            ))
    return_energy = move_energy(dist(location, (0.0, 0.0)))
    energy += return_energy
    confirmed = [cell for cell, b in enumerate(belief)
                 if state_target_probability(b) >= CONFIRM_THRESHOLD]
    correct = sum(scenario.targets[cell] for cell in confirmed)
    target_count = sum(scenario.targets)
    brier = sum((state_target_probability(p) - int(truth))**2
                for p, truth in zip(belief, scenario.targets)) / len(belief)
    result = Result(difficulty, scenario_id, policy, target_count,
                    sum(v > 0 for v in visits), correct,
                    len(confirmed) - correct,
                    correct / target_count if target_count else 1.0,
                    correct / energy if energy > 0 else 0.0,
                    energy, actions, brier, energy + RESERVE_WH <= budget_wh + 1e-9)
    return result, trace


def experiments(trials: int, seed: int, budget_wh: float) -> list[Result]:
    results: list[Result] = []
    for group, difficulty in enumerate(DIFFICULTIES):
        for index in range(trials):
            scenario_id = group * trials + index
            scenario = make_scenario(seed + scenario_id * 8191, difficulty)
            for policy in POLICIES:
                result, _ = run_search(scenario, policy, budget_wh, difficulty, scenario_id)
                results.append(result)
    return results


def export_csv(path: Path, entries: Sequence) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not entries:
        return
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(asdict(entries[0])))
        writer.writeheader()
        writer.writerows(asdict(entry) for entry in entries)


def output_viewer(path: Path, scenario: Scenario, traces: dict[str, list[TraceStep]],
                  results: dict[str, Result], budget_wh: float) -> None:
    """Export a self-contained, offline visualizer; truth is an evaluation overlay."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "targets": [i for i, present in enumerate(scenario.targets) if present],
        "cell_priors": [cell_target_prior(cell) for cell in range(GRID * GRID)],
        "traces": {k: [asdict(item) for item in v] for k, v in traces.items()},
        "results": {k: asdict(v) for k, v in results.items()},
        "parameters": {"grid": GRID, "budget_wh": budget_wh, "reserve_wh": RESERVE_WH}
    }
    template = Path(__file__).with_name("viewer_template.html").read_text(encoding="utf-8")
    # JSON embedded as a JS literal. Escaping '<' prevents accidental script termination.
    data = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    path.write_text(template.replace("/*__DATA__*/ null", data), encoding="utf-8")


def print_summary(results: Sequence[Result]) -> None:
    print("\nCERBERUS v0.3 — SYNTHETIC SENSOR AND ENERGY ASSUMPTIONS")
    print("Method           Recall  Correct/Wh   False    Energy Wh   Brier  Actions")
    for policy in POLICIES:
        selected = [row for row in results if row.policy == policy]
        def avg(name: str) -> float:
            return sum(getattr(row, name) for row in selected) / len(selected)
        print(f"{policy:<16} {avg('recall'):>5.3f}      {avg('correct_per_wh'):>7.4f}"
              f"   {avg('false_confirmations'):>6.3f}   {avg('energy_wh'):>8.3f}"
              f"   {avg('brier'):>5.3f}    {avg('actions'):>5.1f}")
    if not all(row.safe_return for row in results):
        raise AssertionError("Simplified return-energy invariant failed")
    print("Safe-return check: passed for all trajectories (simplified energy model).")
    print("CAUTION: this is not real-image validation or a proven search advantage.\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=30,
                        help="Scenarios per difficulty; default 30 (90 total)")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--budget-wh", type=float, default=20.0)
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    args = parser.parse_args()
    if args.trials < 1 or args.budget_wh <= RESERVE_WH + observation_energy():
        parser.error("Trials must be positive and energy budget must exceed reserve and one observation")
    results = experiments(args.trials, args.seed, args.budget_wh)
    export_csv(args.output_dir / "experiment_results.csv", results)
    print_summary(results)
    demo_scenario = make_scenario(args.seed + 1_234_567, "medium")
    demo_traces: dict[str, list[TraceStep]] = {}
    demo_results: dict[str, Result] = {}
    all_traces: list[TraceStep] = []
    for policy in POLICIES:
        result, trace = run_search(demo_scenario, policy, args.budget_wh, "medium", -1, True)
        demo_traces[policy] = trace
        demo_results[policy] = result
        all_traces.extend(trace)
    export_csv(args.output_dir / "demo_trace.csv", all_traces)
    output_viewer(args.output_dir / "mission_viewer.html", demo_scenario, demo_traces, demo_results, args.budget_wh)
    print(f"Saved {len(results)} experiment records and an offline viewer in {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
