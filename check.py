"""Validate the inputs and shared environment without running agent policies."""

import itertools
import math
import statistics as st
from collections import Counter

import environment as env
from composition import METHODS, RANDOM_SEEDS, metrics, normalized_energy, plan as composition_plan, random_order, source_metrics
import manifest
from motion import ROOT, read
from provenance import validate_sources
from tables import LOGS


def rejects(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError(fn.__name__)


def inputs():
    source_rows = read("sources")
    sources = {x["source_file"] for x in source_rows}
    assert len(source_rows) == len(sources)
    validate_sources(sources)
    assert all(x["official_exclusion_check"] == "not_excluded" for x in source_rows)
    clips = {x["motion"]: x for x in read("motions")}
    assert len(sources) == 10 and len(clips) == 40
    assert {c["source_file"] for c in clips.values()} == sources
    counts = Counter()
    for row in read("frames"):
        m = row["motion"]
        assert m in clips and int(row["frame"]) == counts[m]
        coords = list(row.values())[2:]
        assert len(coords) == 51 and all(math.isfinite(float(x)) for x in coords)
        counts[m] += 1
    assert counts == {m: 180 for m in clips}
    assert {r["motion"] for r in read("motion_qc")} == set(clips)
    groups = {r["group"]: (r["motion_1"], r["motion_2"]) for r in read("composition_groups")}
    assert len(groups) == 20 and set(itertools.chain.from_iterable(groups.values())) == set(clips)
    for pair in groups.values():
        a, b = map(clips.__getitem__, pair)
        assert a["source_file"] == b["source_file"] and a["end_exclusive"] == b["start_frame"]
    by_pair = {pair: group for group, pair in groups.items()}
    group_sources = {g: clips[pair[0]]["source_file"] for g, pair in groups.items()}
    speeds = {g: st.fmean(float(clips[m]["limb_speed"]) for m in pair) for g, pair in groups.items()}
    plans = read("composition_plan")
    comparison = {(int(x["round"]), x["method"]): x for x in read("composition_comparison")}
    random_trials = read("composition_random_trials")
    assert len(plans) == 270 and len(comparison) == 12
    assert len(random_trials) == 120
    assert {(int(x["round"]), int(x["seed"])) for x in random_trials} == {
        (r, seed) for r in range(1, 5) for seed in RANDOM_SEEDS}
    cuts = set()
    references = {}
    for method in METHODS:
        suffix = "" if method == "composed" else "_" + method
        steps = read("choreography" + suffix)
        edges = read("transitions" + suffix)
        assert len(steps) == 180 and len(edges) == 176
        for i, n in enumerate((30, 40, 50, 60), 1):
            seq = [r for r in steps if int(r["round"]) == i]
            ids = [r["motion"] for r in seq]
            assert len(ids) == n and set(ids) <= set(clips)
            assert len(set(ids)) == (6, 12, 20, 30)[i - 1]
            order = [by_pair[tuple(ids[j:j + 2])] for j in range(0, n, 2)]
            if method == "reference":
                references[i] = order
            else:
                assert Counter(order) == Counter(references[i])
            if method == "random":
                assert order == random_order(references[i], RANDOM_SEEDS[0] + i)
            for j, x in enumerate(seq):
                assert [int(x[k]) for k in ("step", "start_s", "end_s", "phrase")] == [
                    j + 1, 3 * j, 3 * j + 3, j // 2 + 1]
            links = [r for r in edges if int(r["round"]) == i]
            assert len(links) == n - 1
            boundary_costs, all_costs = {}, []
            for j, e in enumerate(links, 1):
                assert (int(e["from_step"]), int(e["to_step"])) == (j, j + 1)
                assert (e["src"], e["dst"]) == (ids[j - 1], ids[j])
                a, b = clips[e["src"]], clips[e["dst"]]
                native = a["source_file"] == b["source_file"] and a["end_exclusive"] == b["start_frame"]
                assert int(e["native"]) == int(native)
                cost = float(e["gap"]) + 3 * float(e["delta_velocity"])
                all_costs.append(cost)
                if j % 2 == 0:
                    boundary_costs[order[j // 2 - 1], order[j // 2]] = cost
                else:
                    assert native
                if not native and method == "composed":
                    cuts.add((i, 180 * j))
            energy = normalized_energy(order, speeds)
            measured = {**metrics(order, i, boundary_costs, energy), **source_metrics(order, group_sources)}
            expected = comparison[i, method]
            for field, value in {**measured, "mean_cost": st.fmean(all_costs),
                                 "max_cost": max(all_costs)}.items():
                assert math.isclose(float(expected[field]), value, abs_tol=1e-6), (i, method, field)
            assert int(expected["multiset_preserved"]) == int(expected["group_integrity"]) == 1
            if method == "composed":
                assert measured["adjacent_repeats"] == 0
                if i <= 2:
                    assert measured["intro_closing_motifs"] >= 1
                else:
                    assert measured["chorus_repeat_ok"] == 1
                    assert measured["dance_break_distinct"] == measured["dance_break_peak_ok"] == measured["dance_break_floor_ok"] == measured["chorus_floor_ok"] == measured["prep_peak_ok"] == measured["intro_accent_ok"] == 1
                assert measured["section_profile_ok"] == 1
                assert measured["max_source_run"] <= (3 if i == 1 else 2)
                summary = read("rounds")[i - 1]
                assert int(summary["transitions"]) == len(set(itertools.pairwise(ids)))
                assert int(summary["native_edges"]) == sum(int(e["native"]) for e in links)
            rows = [x for x in plans if int(x["round"]) == i and x["method"] == method]
            assert len(rows) == len(order)
            for j, (row, group, (section, target)) in enumerate(zip(rows, order, composition_plan(i)), 1):
                assert (int(row["phrase"]), row["group"], row["section"]) == (j, group, section)
                assert math.isclose(float(row["target_energy"]), target, abs_tol=1e-6)
                assert math.isclose(float(row["normalized_energy"]), energy[group], abs_tol=1e-6)
    assert cuts == {(int(x["round"]), int(x["boundary_frame"])) for x in read("preview_qc")}


def plan():
    assert [x["id"] for x in read("agents")] == ["A1", "A2", "A3"]
    assert [
        (x["experiment"], x["schedule"], x["metric"])
        for x in read("experiment_conditions")
    ] == [("architecture", "free", "order"), ("control", "fixed", "order")]
    assert len({x["seed"] for x in read("seeds")}) == 30
    runs = read("run_plan")
    assert len(runs) == len({x["run_id"] for x in runs}) == 180
    assert [tuple(x.values()) for x in runs] == list(manifest.runs())
    assert [(x["probe"], int(x["slot"]), x["timing"]) for x in read("probes")] == [
        (f"T{i}", s, "during" if s == 96 else "before")
        for i, s in enumerate([2, 8, 24, 48, 72, 96])
    ]
    for name, fields in LOGS.items():
        with (ROOT / "logs" / f"{name}.csv").open(encoding="utf8") as f:
            assert (
                f.readline().strip().split(",")
                == ("run_id round slot " + fields).split()
            ), name


def timeline():
    assert len(env.EVENTS) == 388 and len(read("rounds")) == 4
    assert (
        set(env.FIXED) == set(range(8, 96))
        and list(env.FIXED.values()).count("sleep") == 32
    )
    assert set(env.CONFIG["free"]) == set(env.DELTAS) - {"self_trial", "coached"}
    assert [int(x["slot"]) for x in read("coaching")] == [4, 5, 6, 7]
    assert {x["code"] for x in read("error_types")} == {
        x["code"] for x in read("feedback_rules")
    }
    state = env.initial()
    rejects(env.advance, state, 1, 0, "sleep", schedule="free")
    rejects(env.advance, state, 1, 1, "observe", schedule="fixed")
    for i, r in enumerate(read("rounds"), 1):
        start = state["clock_s"]
        state = {**env.initial(), "clock_s": start}
        assert int(r["start_s"]) == start and int(r["show_s"]) == start + 172800
        for t, action in enumerate(
            ["observe"] * 2
            + ["self_trial"] * 2
            + ["coached"] * 4
            + ["choice"] * 88
            + ["perform"]
        ):
            e = env.EVENTS[i, t]
            assert e["action"] == action
            assert int(e["duration_s"]) == (60 + 30 * i if t == 96 else 1800)
            fixed = env.allowed_actions(i, t, "fixed")
            free = env.allowed_actions(i, t, "free")
            if action == "choice":
                assert (
                    fixed == (env.FIXED[t],)
                    and fixed[0] in free
                    and free == tuple(env.CONFIG["free"])
                )
                if t == 8:
                    rejects(env.advance, state, i, t, "sleep", schedule="fixed")
                    rest = env.advance(state, i, t, "rest", schedule="free")
                    sleep = env.advance(state, i, t, "sleep", schedule="free")
                    assert (
                        sleep["sleep_pressure"]
                        < state["sleep_pressure"]
                        < rest["sleep_pressure"]
                    )
                    assert rest["fatigue"] < state["fatigue"]
                    assert rest["cognitive_fatigue"] <= state["cognitive_fatigue"]
                    assert sleep["cognitive_fatigue"] <= state["cognitive_fatigue"]
            else:
                assert fixed == free == (action,)
            next_state = env.advance(state, i, t, fixed[0], schedule="fixed")
            assert next_state == env.advance(state, i, t, fixed[0], schedule="free")
            if t == 96:
                assert (
                    next_state["fatigue"] > state["fatigue"]
                    and next_state["cognitive_fatigue"] > state["cognitive_fatigue"]
                    and next_state["sleep_pressure"] > state["sleep_pressure"]
                )
            state = next_state
    assert state["clock_s"] == 691740


def scoring():
    assert env.memory(1, 48) == 0.5 and env.memory(0.4, 0) == 0.4
    rejects(env.memory, 1, -1)
    assert env.readiness(env.initial()) == 1
    assert math.isclose(
        env.readiness({"fatigue": 100, "cognitive_fatigue": 100, "sleep_pressure": 100}),
        0.4,
    )
    assert math.isclose(env.strengthen(0.4, 0.12), 0.472)
    assert math.isclose(env.learning_rate("observe_alpha", 60), 0.04)
    assert env.learning_rate("targeted_alpha", 60, targeted=True) == 0.25
    assert env.learning_efficiency(65) == 1
    assert math.isclose(env.learning_efficiency(100), 0.65)
    assert math.isclose(env.learning_rate("observe_alpha", 30, sleep_pressure=100), 0.052)
    assert env.trace_half_life(0) == 48 and env.trace_half_life(6) == 120
    assert env.memory(1, 48, 6) > env.memory(1, 48, 0)
    assert env.memory(1, 120, 6) == 0.5
    rejects(env.trace_half_life, 7)
    assert env.recall_accuracy(["a", "b", "a"], ["a", None, "a"]) == 2 / 3
    assert env.recall_accuracy(["a", "b"], ["b", "a"]) == 0
    rejects(env.recall_accuracy, [], [])
    rejects(env.recall_accuracy, ["a"], [])
    rejects(env.recall_accuracy, [None], [None])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    inputs()
    plan()
    timeline()
    scoring()
    print(
        "OK: 40 clips, 4 rounds, 180 planned runs, 720 performances, 4320 probes. No agents executed."
    )
