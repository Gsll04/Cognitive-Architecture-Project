"""Data contract and reference calculations. No training or hard-coded decisions."""

import json
import math

from motion import ROOT, read

C = json.loads((ROOT / "data/config.json").read_text())
EVENTS = {(int(e["round"]), int(e["slot"])): e for e in read("schedule")}
A = {x["action"]: x for x in read("actions")}
W = {x["metric"]: float(x["weight"]) for x in read("jury_criteria")}
STAKES = {int(x["round"]): float(x["stakes"]) for x in read("round_context")}


def clamp(x: float, m: float = 1.0) -> float:
    if not math.isfinite(x):
        raise ValueError("nonfinite")
    return max(0, min(m, x))


def profile(agent, combined=False):
    p = next(r for r in read("agents") if r["id"] == agent)
    for f in [
        "personality_profiles",
        "physical_parameters",
        "sleep_parameters",
        "emotional_parameters",
        "cognitive_parameters",
    ] + (["profile_variants"] if combined and agent.startswith("B") else []):
        row = next(r for r in read(f) if r["id"] == agent)
        p.update({k: float(v) for k, v in row.items() if k != "id"})
    return p


def initial(p):
    return dict(
        {
            k: p[k]
            for k in [
                "fatigue",
                "sleep_pressure",
                "motivation",
                "confidence",
                "anxiety",
            ]
        },
        continuous_active_min=0,
        continuous_sleep_min=0,
        bonus=0,
        clock_s=0,
    )


def advance(p, state, r, t, action, success=None, c=C):
    e = EVENTS[r, t]
    if state["clock_s"] != int(e["global_start_s"]):
        raise ValueError("clock mismatch")
    if action not in (c["free"] if e["action"] == "choice" else [e["action"]]):
        raise ValueError("schedule")
    s = state.copy()
    sec = int(e["duration_s"])
    s["clock_s"] += sec
    nap = action == "sleep"
    active = float(A[action]["active_min"]) if action != "perform" else sec / 60
    delta = (
        float(A[action]["fatigue_delta"])
        if action != "perform"
        else active * c["show_fatigue_per_min"]
    )
    s["fatigue"] = clamp(
        s["fatigue"] + delta * p["load_factor" if delta > 0 else "recovery_factor"], 100
    )
    s["continuous_active_min"] = s["continuous_active_min"] + active if active else 0
    s["continuous_sleep_min"] = s["continuous_sleep_min"] + sec / 60 if nap else 0
    target = 0 if nap else 100
    s["sleep_pressure"] = clamp(
        target
        + (s["sleep_pressure"] - target)
        * math.exp(-sec / 3600 / p["asleep_tau_h" if nap else "awake_tau_h"])
        + (c["show_sleep_event"] if action == "perform" else 0),
        100,
    )
    s["bonus"] = (
        min(c["sleep_bonus_cap"], s["bonus"] + p["consolidation_rate"] * sec / 3600)
        if nap
        else 0
    )
    if success is not None:
        if not 0 <= success <= 1 or nap or action == "rest":
            raise ValueError("bad feedback")
        err = success - state["confidence"]
        s["confidence"] = clamp(s["confidence"] + c["confidence_rate"] * err)
        s["motivation"] = clamp(s["motivation"] + c["motivation_rate"] * err)
    urgency = (t / 96) ** 2
    target_anxiety = (
        p["anxiety_sensitivity"] * STAKES[r] * urgency * (1 - s["confidence"])
    )
    s["anxiety"] = clamp(
        s["anxiety"] + c["anxiety_rate"] * (target_anxiety - s["anxiety"])
    )
    return s


def readiness(p, s, c=C):
    def excess(k, w):
        return max(0, (s[k] - c[w]) / (100 - c[w]))

    workload = clamp(s["continuous_active_min"] / p["overwork_min"] - 1)
    return clamp(
        1
        - c["max_fatigue_penalty"] * excess("fatigue", "fatigue_warning")
        - c["max_sleep_penalty"] * excess("sleep_pressure", "sleep_warning")
        - c["max_overwork_penalty"] * workload
        - c["max_anxiety_penalty"] * s["anxiety"]
    )


def execution(p, s, skill, c=C):
    if not 0 <= skill <= 1:
        raise ValueError("skill")
    return (p["motor_prior"] + (1 - p["motor_prior"]) * skill) * readiness(p, s, c)


def memory(strength, hours, half_life_h, bonus: float = 0.0):
    if hours < 0 or not 0 <= strength <= 1 or not 0 <= bonus <= 1:
        raise ValueError("memory")
    if half_life_h != "off" and half_life_h <= 0:
        raise ValueError("half_life_h")
    base = strength if half_life_h == "off" else strength * 2 ** (-hours / half_life_h)
    return clamp(base + bonus * base * (1 - base))


def transfer(prior, similarity, familiar, competing, c=C):
    return c["transfer_cap"] * prior * similarity * int(familiar), c[
        "interference_cap"
    ] * prior * int(competing)


def monitor(p, s, observed, errors):
    # Errors are past feedback frequencies by motion, never future targets.
    gap = s["confidence"] - observed
    target = (
        max(errors, key=errors.__getitem__)
        if errors and max(errors.values()) > 0
        else None
    )
    return gap, target, (errors[target] * p["error_awareness"] if target else 0)


def preferences(p, s, t, forecasts):
    if set(forecasts) != set(C["free"]) or not 8 <= t < 96:
        raise ValueError("choices")
    # Each tuple contains estimated gain, future readiness, recovery, uncertainty, retry merit.
    return {
        a: p["ambition"] * s["motivation"] * gain
        + p["planning"] * (1 + (t / 96) ** 2) * future
        + p["rest_priority"] * max(s["fatigue"], s["sleep_pressure"]) / 100 * recovery
        - (1 - p["risk_tolerance"]) * risk
        + p["persistence"] * retry
        for a, (gain, future, recovery, risk, retry) in forecasts.items()
    }


def score(metrics):
    if set(metrics) != set(W) or not all(0 <= v <= 1 for v in metrics.values()):
        raise ValueError("metrics")
    return round(100 * sum(W[k] * metrics[k] for k in W), 6)


def select(scores, c=C):
    """Complete four rounds before selection. Equal scores at cutoff require a callback."""
    eligible = {a["id"] for a in read("agents") if a["cohort"] == "audition"}
    if set(scores) != eligible or any(
        len(v) != 4 or not all(0 <= x <= 100 for x in v) for v in scores.values()
    ):
        raise ValueError("All audition scores required")
    totals = {
        i: round(sum(x * w for x, w in zip(v, c["round_weights"])), 6)
        for i, v in scores.items()
    }
    ranked = sorted(
        [
            i
            for i in totals
            if totals[i] >= c["minimum"] and scores[i][-1] >= c["final_minimum"]
        ],
        key=lambda i: (totals[i], scores[i][-1]),
        reverse=True,
    )
    n = c["seats"]
    status = {i: "below_threshold" for i in totals}
    for k, i in enumerate(ranked):
        status[i] = "selected" if k < n else "reserve"
    if 0 < n < len(ranked):

        def key(i):
            return totals[i], scores[i][-1]

        if key(ranked[n - 1]) == key(ranked[n]):
            for i in ranked:
                if key(i) == key(ranked[n]):
                    status[i] = "callback"
    return totals, status


def judge(steps, c=C):
    """One evaluator-aligned entry per target. None for omitted steps.
    For each performed entry provide order_ok, pose_error, offset_ms, gap_ms.
    """
    n = len(steps)
    if n < 2:
        raise ValueError("sequence")
    order = pose = timing = continuity = 0
    for i, x in enumerate(steps):
        if x is None:
            continue
        if x["pose_error"] < 0 or x["gap_ms"] < 0:
            raise ValueError("negative distance")
        order += int(bool(x["order_ok"]))
        pose += clamp(1 - x["pose_error"] / c["max_pose_error"])
        timing += clamp(1 - abs(x["offset_ms"]) / c["max_timing_error_ms"])
        continuity += int(
            i > 0
            and steps[i - 1] is not None
            and x["gap_ms"] <= c["max_timing_error_ms"]
        )
    metrics = {
        "order": order / n,
        "pose": pose / n,
        "timing": timing / n,
        "continuity": continuity / (n - 1),
    }
    return metrics, score(metrics)


def resolve(row):
    """Load one experimental override without changing other runs."""
    p = profile(row["agent"], row["profile_mode"] == "combined")
    c = C.copy()
    factor = row["factor"]
    value = row["level"]
    if factor in p and isinstance(p[factor], float):
        p[factor] = "off" if value == "off" else float(value)
    elif factor in c and isinstance(c[factor], (float, int)):
        c[factor] = float(value)
    else:
        c["condition"] = {factor: value}
    return p, c
