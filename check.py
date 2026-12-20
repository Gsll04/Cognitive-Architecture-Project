import itertools
import math
from collections import Counter

from environment import (
    EVENTS,
    A,
    C,
    W,
    advance,
    initial,
    judge,
    memory,
    monitor,
    profile,
    readiness,
    resolve,
    score,
    select,
    transfer,
)
from manifest import runs
from motion import ROOT, read


def unique(name, key):
    a = read(name)
    assert len({x[key] for x in a}) == len(a)
    return {x[key] for x in a}


agents = unique("agents", "id")
assert agents == {"A1", "A2", "A3", "B1", "B2", "B3"}
for n in (
    "personality_profiles",
    "physical_parameters",
    "sleep_parameters",
    "emotional_parameters",
    "cognitive_parameters",
):
    assert unique(n, "id") == agents
assert unique("profile_variants", "id") == {"B1", "B2", "B3"}
assert unique("error_types", "code") == unique("feedback_rules", "code")
assert len(unique("seeds", "seed")) == 30
assert len(unique("experiment_conditions", "experiment")) == 16
for a, param in zip(
    ["A1", "A2", "A3", "B1", "B2", "B3"],
    [None, None, None, "ambition", "motor_prior", "planning"],
):
    p = profile(a)
    ref = profile("A3")
    assert {k for k in p if isinstance(p[k], float) and p[k] != ref[k]} == (
        {param} if param else set()
    )
assert profile("B3", True)["error_awareness"] == 0.8
assert len(EVENTS) == len(read("schedule")) == 388
assert math.isclose(sum(W.values()), 1) and math.isclose(sum(C["round_weights"]), 1)
assert len(read("rounds")) == 4
clips = unique("motions", "motion")
assert (
    clips == unique("movement_difficulty", "motion") == unique("motion_qc", "motion")
    and len(clips) == 40
)
fr = Counter()
for row in read("frames"):
    assert int(row["frame"]) == fr[row["motion"]] and len(row) == 53
    assert all(math.isfinite(float(x)) for x in list(row.values())[2:])
    fr[row["motion"]] += 1
assert set(fr) == clips and set(fr.values()) == {180}
sim = {(x["src"], x["dst"]): x for x in read("movement_similarity")}
assert len(sim) == 1600
for (a, b), x in sim.items():
    assert (
        x["similarity"] == sim[b, a]["similarity"] and 0 < float(x["similarity"]) <= 1
    )
    if a == b:
        assert float(x["similarity"]) == 1
prev = [0] * 4
for r, row in enumerate(read("rounds"), 1):
    e = [EVENTS[r, t]["action"] for t in range(97)]
    assert e == ["observe"] * 2 + ["self_trial"] * 2 + ["coached"] * 4 + [
        "choice"
    ] * 88 + ["perform"]
    assert int(row["show_s"]) - int(row["start_s"]) == 172800
    q = [x for x in read("choreography") if int(x["round"]) == r]
    assert len(q) * 3 == int(row["duration_s"]) == 60 + 30 * r
    assert all(
        x["motion"] in clips
        and int(x["step"]) == i + 1
        and int(x["start_s"]) == 3 * i
        and int(x["end_s"]) == 3 * i + 3
        for i, x in enumerate(q)
    )
    edges = [(a["motion"], b["motion"]) for a, b in itertools.pairwise(q)]
    assert edges == [
        (x["src"], x["dst"]) for x in read("transitions") if int(x["round"]) == r
    ]
    assert Counter(edges) == {
        (x["src"], x["dst"]): int(x["occurrences"])
        for x in read("transfer_map")
        if int(x["round"]) == r
    }
    vals = [
        float(row[k]) for k in ["steps", "unique_motions", "transitions", "avg_speed"]
    ]
    assert all(x > y for x, y in zip(vals, prev))
    prev = vals
plan = {int(x["slot"]): x["action"] for x in read("fixed_plan")}
assert len(plan) == 88 and list(plan.values()).count("sleep") == 32
for a in sorted(agents):
    p = profile(a)
    for mode in ("fixed", "stress"):
        s = initial(p)
        for (r, t), e in EVENTS.items():
            act = e["action"]
            if act == "choice":
                act = plan[t] if mode == "fixed" else "full_run"
            before = s
            s = advance(p, s, r, t, act)
            assert 0 <= s["sleep_pressure"] <= 100 and 0 <= s["fatigue"] <= 100
            if act == "perform":
                assert (
                    s["sleep_pressure"] >= before["sleep_pressure"]
                    and s["fatigue"] >= before["fatigue"]
                )
                assert (readiness(p, before) > 0.8) == (mode == "fixed")
        assert s["clock_s"] == 691740
assert (
    memory(1, 48, 48) == 0.5
    and memory(0, 8, 48, 0.08) == 0
    and memory(0.5, 8, 48, 0.08) > memory(0.5, 8, 48)
)
assert transfer(1, 1, True, False) == (0.15, 0)
assert score(dict.fromkeys(W, 1)) == 100
assert set(select({i: [80] * 4 for i in ["B1", "B2", "B3"]})[1].values()) == {
    "callback"
}
assert (
    select({"B1": [100] * 3 + [60], "B2": [80] * 4, "B3": [70] * 4})[1]["B1"]
    == "below_threshold"
)
assert set(A) == set(C["free"]) | {"self_trial", "coached", "perform"}
for f in (ROOT / "data").glob("*.csv"):
    if f.stem == "frames":
        continue
    for x in read(f.stem):
        assert None not in x and all(x.values()), f
print(
    "OK: 6 agents, 4 rounds, 7200 frames, 1600 pairs, 16 experiments, 30 seeds, 4656 state updates"
)
assert len(read("sources")) == 10
assert (
    len(read("preview_qc"))
    == sum(int(x["native"]) == 0 for x in read("transitions"))
    == 67
)
assert all(
    float(x["blended_peak_delta"]) < float(x["raw_cut_delta"])
    for x in read("preview_qc")
)
assert len(unique("run_plan", "run_id")) == 5670
assert [list(map(str, x)) for x in runs()] == [
    list(x.values()) for x in read("run_plan")
]
for exp in read("experiment_conditions"):
    for level in exp["levels"].split("|"):
        x = next(
            x
            for x in read("run_plan")
            if x["experiment"] == exp["experiment"] and x["level"] == level
        )
        p, c = resolve(x)
        assert x["agent"] == p["id"]
p = profile("A3")
blocked = {int(x["slot"]): x["action"] for x in read("blocked_plan")}
assert Counter(blocked.values()) == Counter(plan.values())


def peak(choices):
    s = initial(p)
    v = []
    for (r, t), e in EVENTS.items():
        s = advance(p, s, r, t, choices.get(t, e["action"]))
        v.append(s["continuous_active_min"])
    return max(v)


assert peak(plan) < p["overwork_min"] < peak(blocked)
perfect = {"order_ok": True, "pose_error": 0, "offset_ms": 0, "gap_ms": 0}
assert judge([perfect] * 30)[1] == 100 and judge([None] * 30)[1] == 0
assert judge([perfect, None, perfect])[0]["continuity"] == 0
assert advance(p, initial(p), 1, 0, "observe", 0.98)["confidence"] > p["confidence"]
assert advance(p, initial(p), 1, 0, "observe", 0.1)["motivation"] < p["motivation"]
assert monitor(p, initial(p), 0.4, {"M01": 0.2, "M02": 0.9})[1] == "M02"
try:
    advance(p, initial(p), 1, 0, "sleep")
except ValueError:
    pass
else:
    raise AssertionError("illegal action")
print(
    "OK: transition QC, run plan, fatigue contrast, feedback, scoring and schedule guards"
)
assert sum(int(x["simulate"]) for x in read("run_plan")) == 5400
assert len(read("choreography")) == 180 and len(read("transitions")) == 176
assert len(read("coaching")) == 4 and [
    int(x["slot_start"]) for x in read("coaching")
] == list(range(4, 8))
