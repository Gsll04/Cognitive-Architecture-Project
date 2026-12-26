"""Diagnostic schedules for the common environment, not A1/A2/A3 policies.

Run before locking experimental parameters. Pilot seeds are deliberately
disjoint from the main experiment. Outputs are not main experiment results.
"""

import argparse
import csv
import math
import statistics
from pathlib import Path

import environment as env
from motion import read

PILOT_SEEDS = tuple(range(61000, 61012))
SCENARIOS = (
    "full_run_only",
    "recall_only",
    "observe_only",
    "targeted_only",
    "rest_only",
    "sleep_only",
    "balanced",
    "balanced_without_sleep",
    "balanced_observe_instead_of_full_run",
    "balanced_full_run_instead_of_observe",
    "balanced_full_run_instead_of_targeted",
)


def action_for(scenario, observation):
    allowed = observation.allowed_actions
    if len(allowed) == 1:
        return allowed[0]
    if scenario.startswith("balanced"):
        action = env.FIXED[observation.slot]
        replacements = {
            "balanced_without_sleep": ("sleep", "rest"),
            "balanced_observe_instead_of_full_run": ("full_run", "observe"),
            "balanced_full_run_instead_of_observe": ("observe", "full_run"),
            "balanced_full_run_instead_of_targeted": ("targeted", "full_run"),
        }
        replacement = replacements.get(scenario)
        if replacement and action == replacement[0]:
            action = replacement[1]
    else:
        action = scenario.removesuffix("_only")
    if action not in allowed:
        raise ValueError(f"Unexpected action: {action}")
    return action


def simulate(scenario, seed):
    environment = env.DanceEnvironment(seed, condition="free")
    observation = environment.reset()
    while observation is not None:
        observation = environment.step(action_for(scenario, observation)).observation
    result = environment.evaluation()
    assert result.final_clock_s == 691740
    assert len(result.performances) == 4 and len(result.probes) == 24
    rows = []
    for stage in result.performances:
        blocks = [b for b in result.blocks if b.round_id == stage.round_id]
        first = blocks[0]
        start = env.initial()
        assert (first.fatigue_before, first.cognitive_before, first.sleep_before) == (
            start["fatigue"], start["cognitive_fatigue"], start["sleep_pressure"])
        assert all(v == 0 for v in first.memory_before)
        assert all(v == 0 for v in first.stability_evidence_before)
        initial_block = blocks[8]  # after 4 common preparation hours
        stage_block = blocks[96]
        free_blocks = blocks[8:96]
        assert len(free_blocks) == 88
        actions = [b.action for b in free_blocks]
        trace_at_4h = statistics.fmean(initial_block.memory_before)
        trace_at_stage = statistics.fmean(stage_block.memory_before)
        evidence_at_4h = statistics.fmean(initial_block.stability_evidence_before)
        evidence_at_stage = statistics.fmean(stage_block.stability_evidence_before)
        stable_fraction = statistics.fmean(
            value == int(env.COGNITIVE["stability_retrievals"])
            for value in stage_block.stability_evidence_before
        )
        learning_blocks = [
            b for b in free_blocks
            if b.action in env.FULL_ATTEMPTS or b.action in ("observe", "targeted", "recall")
        ]
        efficiency = (
            statistics.fmean(env.learning_efficiency(b.sleep_after) for b in learning_blocks)
            if learning_blocks else None
        )
        before = {
            "fatigue": stage.fatigue,
            "cognitive_fatigue": stage.cognitive_fatigue,
            "sleep_pressure": stage.sleep_pressure,
        }
        rows.append(
            {
                "scenario": scenario,
                "pilot_seed": seed,
                "round": stage.round_id,
                "accuracy": stage.accuracy,
                "fatigue": stage.fatigue,
                "cognitive_fatigue": stage.cognitive_fatigue,
                "sleep_pressure": stage.sleep_pressure,
                "readiness": env.readiness(before),
                "memory_at_4h": trace_at_4h,
                "memory_at_stage": trace_at_stage,
                "stability_evidence_at_4h": evidence_at_4h,
                "stability_evidence_at_stage": evidence_at_stage,
                "stable_fraction": stable_fraction,
                "practice_learning_efficiency": efficiency,
                "observe_h": actions.count("observe") / 2,
                "full_run_h": actions.count("full_run") / 2,
                "targeted_h": actions.count("targeted") / 2,
                "recall_h": actions.count("recall") / 2,
                "rest_h": actions.count("rest") / 2,
                "sleep_h": actions.count("sleep") / 2,
            }
        )
        if scenario in ("rest_only", "sleep_only"):
            # Memory is only decayed during the entire 44-hour decision window.
            assert stage_block.stability_evidence_before == initial_block.stability_evidence_before
            assert all(
                math.isclose(after, env.memory(before, 44, evidence))
                for before, after, evidence in zip(
                    initial_block.memory_before, stage_block.memory_before,
                    initial_block.stability_evidence_before)
            )
        if scenario in ("observe_only", "targeted_only"):
            assert stage_block.stability_evidence_before == initial_block.stability_evidence_before
    return rows


def summarize(rows):
    fields = (
        "accuracy",
        "fatigue",
        "cognitive_fatigue",
        "sleep_pressure",
        "readiness",
        "memory_at_4h",
        "memory_at_stage",
        "stability_evidence_at_4h",
        "stability_evidence_at_stage",
        "stable_fraction",
        "observe_h",
        "full_run_h",
        "targeted_h",
        "recall_h",
        "rest_h",
        "sleep_h",
    )
    for scenario in SCENARIOS:
        subset = [r for r in rows if r["scenario"] == scenario]
        assert len(subset) == len(PILOT_SEEDS) * 4
        efficiencies = [r["practice_learning_efficiency"] for r in subset
                        if r["practice_learning_efficiency"] is not None]
        yield {
            "scenario": scenario,
            **{field: statistics.fmean(r[field] for r in subset) for field in fields},
            "practice_learning_efficiency": (
                statistics.fmean(efficiencies) if efficiencies else None),
        }


def write_csv(path, rows):
    rows = list(rows)
    with path.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def validate(rows):
    """Check model mechanics without requiring a policy to win."""
    keyed = {(r["scenario"], r["pilot_seed"], r["round"]): r for r in rows}
    for seed in PILOT_SEEDS:
        # With each round reset, common preparation is identical for every
        # schedule at that seed and round, not only at round 1.
        sleep = keyed["sleep_only", seed, 1]
        rest = keyed["rest_only", seed, 1]
        assert math.isclose(sleep["memory_at_4h"], rest["memory_at_4h"])
        assert math.isclose(sleep["memory_at_stage"], rest["memory_at_stage"])
        assert sleep["sleep_pressure"] < rest["sleep_pressure"]
        for scenario in ("recall_only", "observe_only"):
            role = keyed[scenario, seed, 1]
            assert role["fatigue"] < role["cognitive_fatigue"]
        full = keyed["full_run_only", seed, 1]
        assert full["fatigue"] == full["cognitive_fatigue"] == 100
        for round_id in range(1, 5):
            balanced = keyed["balanced", seed, round_id]
            awake = keyed["balanced_without_sleep", seed, round_id]
            assert all(
                math.isclose(keyed[scenario, seed, round_id]["memory_at_4h"],
                             balanced["memory_at_4h"])
                for scenario in SCENARIOS
            )
            assert balanced["practice_learning_efficiency"] >= awake["practice_learning_efficiency"]
            for key in ("observe_h", "full_run_h", "targeted_h", "recall_h"):
                assert balanced[key] == awake[key]
            assert awake["sleep_h"] == 0
            assert awake["rest_h"] == balanced["sleep_h"] + balanced["rest_h"]
            assert balanced["sleep_pressure"] < awake["sleep_pressure"]



def sensitivity(rows):
    """One-factor-at-a-time pilot checks; never write to the configuration."""
    cases = (
        ("observe_alpha", (0.12, 0.16), (
            "balanced", "balanced_observe_instead_of_full_run",
            "balanced_full_run_instead_of_observe")),
        ("targeted_alpha", (0.20, 0.30), ("balanced",)),
        ("half_life_h", (36, 60), ("balanced", "sleep_only")),
        ("sleep_learning_max_penalty", (0.20, 0.50),
         ("balanced_without_sleep", "full_run_only")),
        ("stable_half_life_h", (96, 144),
         ("balanced", "balanced_full_run_instead_of_targeted")),
    )
    metrics = ("accuracy", "memory_at_stage", "readiness",
               "stability_evidence_at_stage", "stable_fraction")
    for parameter, alternatives, scenarios in cases:
        original = env.COGNITIVE[parameter]
        for scenario in scenarios:
            baseline = [r for r in rows if r["scenario"] == scenario]
            yield {
                "parameter": parameter, "value": float(original),
                "scenario": scenario, "baseline": True,
                **{key: statistics.fmean(float(r[key]) for r in baseline)
                   for key in metrics},
            }
        try:
            for value in alternatives:
                env.COGNITIVE[parameter] = str(value)
                for scenario in scenarios:
                    sample = [
                        row for seed in PILOT_SEEDS
                        for row in simulate(scenario, seed)
                    ]
                    yield {
                        "parameter": parameter, "value": value,
                        "scenario": scenario, "baseline": False,
                        **{key: statistics.fmean(r[key] for r in sample)
                           for key in metrics},
                    }
        finally:
            env.COGNITIVE[parameter] = original


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/pilot-memory-v2"))
    parser.add_argument("--sensitivity", action="store_true",
                        help="also run one-factor-at-a-time pilot checks")
    args = parser.parse_args()
    main_seeds = {int(r["seed"]) for r in read("seeds")}
    assert not main_seeds.intersection(PILOT_SEEDS)
    rows = []
    for scenario in SCENARIOS:
        for seed in PILOT_SEEDS:
            rows.extend(simulate(scenario, seed))
    validate(rows)
    summary = list(summarize(rows))
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "performances.csv", rows)
    write_csv(args.output / "summary.csv", summary)
    print(f"{len(SCENARIOS)} schedules × {len(PILOT_SEEDS)} pilot seeds; "
          f"{len(rows)} performances. All diagnostic assertions passed.")
    print("Scenario                                  Accuracy  Memory Readiness     F     C     S Stable%")
    for row in summary:
        print(f'{row["scenario"]:<41} {row["accuracy"]:>7.1%} '
              f'{row["memory_at_stage"]:>7.3f} {row["readiness"]:>9.3f} '
              f'{row["fatigue"]:>5.1f} {row["cognitive_fatigue"]:>5.1f} '
              f'{row["sleep_pressure"]:>5.1f} {row["stable_fraction"]:>7.1%}')
    if args.sensitivity:
        write_csv(args.output / "sensitivity.csv", sensitivity(rows))
        print("Sensitivity checks written; default coefficients restored.")
    print("Pilot only; no agent strategies evaluated.")


if __name__ == "__main__":
    main()
