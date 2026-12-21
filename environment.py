"""Shared state and evaluator. Agents supply their own free-practice decisions."""

import json
import math

from motion import ROOT, read

CONFIG = json.loads((ROOT / "data/config.json").read_text(encoding="utf8"))
EVENTS = {(int(e["round"]), int(e["slot"])): e for e in read("schedule")}
DELTAS = {x["action"]: float(x["fatigue_delta"]) for x in read("actions")}
FIXED = {int(x["slot"]): x["action"] for x in read("fixed_plan")}
SLEEP = read("sleep_parameters")[0]
PHYSICAL = read("physical_parameters")[0]
COGNITIVE = read("cognitive_parameters")[0]


def initial():
    return {
        "clock_s": 0,
        "fatigue": float(PHYSICAL["initial_fatigue"]),
        "sleep_pressure": float(SLEEP["initial_pressure"]),
    }


def allowed_actions(round_id, slot, schedule):
    """Return permitted actions without choosing a practice strategy."""
    if schedule not in ("fixed", "free"):
        raise ValueError("unknown schedule")
    action = EVENTS[round_id, slot]["action"]
    if action != "choice":
        return (action,)
    return (FIXED[slot],) if schedule == "fixed" else tuple(CONFIG["free"])


def advance(state, round_id, slot, action, *, schedule):
    e = EVENTS[round_id, slot]
    if state["clock_s"] != int(e["global_start_s"]):
        raise ValueError("clock mismatch")
    if action not in allowed_actions(round_id, slot, schedule):
        raise ValueError("action outside schedule")
    seconds = int(e["duration_s"])
    show = action == "perform"
    delta = seconds / 60 * CONFIG["show_fatigue_per_min"] if show else DELTAS[action]
    sleeping = action == "sleep"
    target = 0 if sleeping else 100
    tau = float(SLEEP["asleep_tau_h" if sleeping else "awake_tau_h"])
    pressure = target + (state["sleep_pressure"] - target) * math.exp(
        -seconds / 3600 / tau
    )
    if show:
        pressure += CONFIG["show_sleep_event"]
    return {
        "clock_s": state["clock_s"] + seconds,
        "fatigue": min(100, max(0, state["fatigue"] + delta)),
        "sleep_pressure": min(100, max(0, pressure)),
    }


def readiness(state):
    """Shared multiplier for recall. Never apply a second penalty to accuracy."""

    def excess(key, threshold):
        limit = CONFIG[threshold]
        return max(0, (state[key] - limit) / (100 - limit))

    return (
        1
        - CONFIG["max_fatigue_penalty"] * excess("fatigue", "fatigue_warning")
        - CONFIG["max_sleep_penalty"] * excess("sleep_pressure", "sleep_warning")
    )


def memory(strength, hours):
    """Decay only a common movement trace for elapsed time in hours."""
    if not 0 <= strength <= 1 or not math.isfinite(hours) or hours < 0:
        raise ValueError("invalid trace or elapsed time")
    return strength * 2 ** (-hours / float(COGNITIVE["half_life_h"]))


def recall_accuracy(target, recalled):
    """Evaluator only. Exactly one response per position, None for omissions."""
    if not target or len(target) != len(recalled) or not all(target):
        raise ValueError("expected a nonempty target and one answer per position")
    return sum(a == b for a, b in zip(target, recalled)) / len(target)
