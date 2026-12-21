"""Validate the inputs and shared environment without running agent policies."""

import itertools
import math
from collections import Counter

import environment as env
import manifest
from motion import ROOT, read
from tables import LOGS


def rejects(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError(fn.__name__)


def inputs():
    sources = {x["source_file"] for x in read("sources")}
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
    steps = read("choreography")
    edges = read("transitions")
    assert len(steps) == 180 and len(edges) == 176
    cuts = set()
    for i, n in enumerate((30, 40, 50, 60), 1):
        seq = [r for r in steps if int(r["round"]) == i]
        ids = [r["motion"] for r in seq]
        assert len(ids) == n and set(ids) <= set(clips)
        assert len(set(ids)) == (6, 12, 20, 30)[i - 1]
        assert len(set(itertools.pairwise(ids))) == (6, 20, 30, 43)[i - 1]
        for j, x in enumerate(seq):
            assert [int(x[k]) for k in ("step", "start_s", "end_s")] == [
                j + 1,
                3 * j,
                3 * j + 3,
            ]
        links = [r for r in edges if int(r["round"]) == i]
        assert len(links) == n - 1
        for j, e in enumerate(links, 1):
            assert (e["src"], e["dst"]) == (ids[j - 1], ids[j])
            a, b = clips[e["src"]], clips[e["dst"]]
            native = (
                a["source_file"] == b["source_file"]
                and a["end_exclusive"] == b["start_frame"]
            )
            assert int(e["native"]) == int(native)
            if not native:
                cuts.add((i, 180 * j))
    assert len(cuts) == 67 and cuts == {
        (int(x["round"]), int(x["boundary_frame"])) for x in read("preview_qc")
    }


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
            else:
                assert fixed == free == (action,)
            next_state = env.advance(state, i, t, fixed[0], schedule="fixed")
            assert next_state == env.advance(state, i, t, fixed[0], schedule="free")
            if t == 96:
                assert (
                    next_state["fatigue"] > state["fatigue"]
                    and next_state["sleep_pressure"] > state["sleep_pressure"]
                )
            state = next_state
    assert state["clock_s"] == 691740


def scoring():
    assert env.memory(1, 48) == 0.5 and env.memory(0.4, 0) == 0.4
    rejects(env.memory, 1, -1)
    assert env.readiness(env.initial()) == 1
    assert math.isclose(env.readiness({"fatigue": 100, "sleep_pressure": 100}), 0.4)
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
