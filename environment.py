"""Shared dance environment. Policies receive observations, not the answer key."""

import hashlib
import json
import math
import random
from collections import Counter, deque
from dataclasses import dataclass, replace

from motion import ROOT, read

CONFIG = json.loads((ROOT / "data/config.json").read_text(encoding="utf8"))
EVENTS = {(int(e["round"]), int(e["slot"])): e for e in read("schedule")}
ACTIONS = {x["action"]: x for x in read("actions")}
DELTAS = {a: float(x["fatigue_delta"]) for a, x in ACTIONS.items()}
COGNITIVE_DELTAS = {a: float(x["cognitive_delta"]) for a, x in ACTIONS.items()}
FIXED = {int(x["slot"]): x["action"] for x in read("fixed_plan")}
SLEEP = read("sleep_parameters")[0]
PHYSICAL = read("physical_parameters")[0]
COGNITIVE = read("cognitive_parameters")[0]
COACHING = {int(x["slot"]): x for x in read("coaching")}
CUES = {x["code"]: x["cue"] for x in read("feedback_rules")}
PROBE_SLOTS = {int(x["slot"]): x["probe"] for x in read("probes")}
FULL_ATTEMPTS = frozenset(("self_trial", "coached", "full_run"))


def initial():
    return {
        "clock_s": 0,
        "fatigue": float(PHYSICAL["initial_fatigue"]),
        "cognitive_fatigue": float(COGNITIVE["initial_cognitive_fatigue"]),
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


def _clamp(value):
    return min(100, max(0, value))


def advance(state, round_id, slot, action, *, schedule):
    """Advance physical state and clock; no learning or policy selection here."""
    e = EVENTS[round_id, slot]
    if state["clock_s"] != int(e["global_start_s"]):
        raise ValueError("clock mismatch")
    if action not in allowed_actions(round_id, slot, schedule):
        raise ValueError("action outside schedule")
    seconds = int(e["duration_s"])
    show = action == "perform"
    f = seconds / 60 * CONFIG["show_fatigue_per_min"] if show else DELTAS[action]
    c = (
        seconds / 60 * CONFIG["show_cognitive_per_min"]
        if show
        else COGNITIVE_DELTAS[action]
    )
    sleeping = action == "sleep"
    target = 0 if sleeping else 100
    tau = float(SLEEP["asleep_tau_h" if sleeping else "awake_tau_h"])
    pressure = target + (state["sleep_pressure"] - target) * math.exp(
        -seconds / 3600 / tau
    )
    return {
        "clock_s": state["clock_s"] + seconds,
        "fatigue": _clamp(state["fatigue"] + f),
        "cognitive_fatigue": _clamp(state["cognitive_fatigue"] + c),
        "sleep_pressure": _clamp(pressure),
    }


def readiness(state):
    """Apply the three shared penalties once, at retrieval time."""

    def excess(key, threshold):
        limit = CONFIG[threshold]
        return max(0, (state[key] - limit) / (100 - limit))

    return (
        1
        - CONFIG["max_fatigue_penalty"] * excess("fatigue", "fatigue_warning")
        - CONFIG["max_cognitive_penalty"]
        * excess("cognitive_fatigue", "cognitive_warning")
        - CONFIG["max_sleep_penalty"] * excess("sleep_pressure", "sleep_warning")
    )


def trace_half_life(stability_evidence=0):
    """Increase a trace's half-life with verified spaced retrievals."""
    required = int(COGNITIVE["stability_retrievals"])
    if (
        not isinstance(stability_evidence, int)
        or not 0 <= stability_evidence <= required
        or required <= 0
    ):
        raise ValueError("invalid stability evidence")
    base = float(COGNITIVE["half_life_h"])
    maximum = float(COGNITIVE["stable_half_life_h"])
    if not 0 < base <= maximum:
        raise ValueError("invalid half-life configuration")
    return base + (maximum - base) * stability_evidence / required


def memory(strength, hours, stability_evidence=0):
    """Decay a trace; even maximally stable traces have a finite half-life."""
    if not 0 <= strength <= 1 or not math.isfinite(hours) or hours < 0:
        raise ValueError("invalid trace or elapsed time")
    return strength * 2 ** (-hours / trace_half_life(stability_evidence))


def learning_efficiency(sleep_pressure):
    """Logarithmic encoding penalty above the configured sleep threshold."""
    threshold = float(COGNITIVE["sleep_learning_threshold"])
    maximum = float(COGNITIVE["sleep_learning_max_penalty"])
    shape = float(COGNITIVE["sleep_learning_log_shape"])
    if (
        not 0 <= sleep_pressure <= 100
        or not 0 <= threshold < 100
        or not 0 <= maximum <= 1
        or not math.isfinite(shape)
        or shape <= 0
    ):
        raise ValueError("invalid sleep pressure or learning configuration")
    excess = max(0.0, (sleep_pressure - threshold) / (100 - threshold))
    return 1 - maximum * math.log1p(shape * excess) / math.log1p(shape)


def strengthen(strength, alpha):
    """Saturating learning: gain decreases as the trace becomes stronger."""
    if not 0 <= strength <= 1 or not 0 <= alpha <= 1:
        raise ValueError("invalid trace or learning coefficient")
    return strength + alpha * (1 - strength)


def learning_rate(key, sequence_length, *, targeted=False, sleep_pressure=0):
    """Fixed practice budget and sleep-dependent encoding efficiency."""
    if sequence_length <= 0:
        raise ValueError("empty sequence")
    rate = float(COGNITIVE[key])
    if not targeted:
        rate *= float(COGNITIVE["reference_steps"]) / sequence_length
    return min(1.0, rate * learning_efficiency(sleep_pressure))


def recall_accuracy(target, recalled):
    """Evaluator only. Exactly one response per position, None for omissions."""
    if not target or len(target) != len(recalled) or not all(target):
        raise ValueError("expected a nonempty target and one answer per position")
    return sum(a == b for a, b in zip(target, recalled)) / len(target)


@dataclass(frozen=True)
class Observation:
    round_id: int
    slot: int
    clock_s: int
    remaining_blocks: int
    fatigue: float
    cognitive_fatigue: float
    sleep_pressure: float
    last_accuracy: float | None
    repeated_error: int | None
    previous_action: str | None
    action_streak: int
    blocks_since_full_run: int | None
    allowed_actions: tuple[str, ...]


@dataclass(frozen=True)
class Trace:
    motion: str | None = None
    strength: float = 0.0
    stability_evidence: int = 0
    last_stability_s: int | None = None


@dataclass(frozen=True)
class Error:
    position: int
    kind: str
    cue: str


@dataclass(frozen=True)
class Feedback:
    action: str
    correct: int | None = None
    total: int | None = None
    errors: tuple[Error, ...] = ()
    targeted_positions: tuple[int, ...] = ()
    coach_focus: str | None = None
    coach_cue: str | None = None

    @property
    def accuracy(self):
        return None if self.total is None else self.correct / self.total


@dataclass(frozen=True)
class StepResult:
    observation: Observation | None
    feedback: Feedback | None
    done: bool
    completed_round: int | None = None


@dataclass(frozen=True)
class ProbeResult:
    round_id: int
    slot: int
    probe: str
    correct: int
    total: int
    fatigue: float
    cognitive_fatigue: float
    sleep_pressure: float

    @property
    def accuracy(self):
        return self.correct / self.total


@dataclass(frozen=True)
class BlockRecord:
    round_id: int
    slot: int
    action: str
    clock_before_s: int
    clock_after_s: int
    fatigue_before: float
    fatigue_after: float
    cognitive_before: float
    cognitive_after: float
    sleep_before: float
    sleep_after: float
    memory_before: tuple[float, ...]
    memory_after: tuple[float, ...]
    stability_evidence_before: tuple[int, ...]
    stability_evidence_after: tuple[int, ...]
    recalled: tuple[str | None, ...] | None
    feedback: Feedback | None


@dataclass(frozen=True)
class RunEvaluation:
    blocks: tuple[BlockRecord, ...]
    probes: tuple[ProbeResult, ...]
    final_clock_s: int

    @property
    def performances(self):
        return tuple(p for p in self.probes if p.probe == "T5")


class DanceEnvironment:
    """One independent four-round run.

    The experiment runner owns this object. It passes only Observation and
    permitted Feedback to a policy, and reads diagnostics after the run.
    """

    def __init__(self, seed: int, condition: str = "free"):
        if condition not in ("fixed", "free"):
            raise ValueError("unknown condition")
        self._seed = seed
        self._condition = condition
        self._targets = {}
        for row in read("choreography"):
            self._targets.setdefault(int(row["round"]), []).append(row["motion"])
        self._targets = {r: tuple(seq) for r, seq in self._targets.items()}
        self.reset()

    def reset(self):
        self._state = initial()
        self._round = 1
        self._slot = 0
        self._done = False
        self._blocks = []
        self._probes = []
        self._reset_round()
        return self.observe()

    def _reset_round(self):
        # Every 48-hour task starts with identical physical conditions.
        # The continuous clock still indexes the experiment's schedule.
        self._state = {**initial(), "clock_s": self._state["clock_s"]}
        self._trace = [Trace() for _ in self._targets[self._round]]
        self._last_accuracy = None
        self._error_history = deque(maxlen=3)
        self._pair_counts = Counter()
        self._previous_action = None
        self._action_streak = 0
        self._blocks_since_full_run = None

    def _repeated_error(self):
        counts = Counter(p for errors in self._error_history for p in errors)
        candidates = [p for p, count in counts.items() if count >= 2]
        return min(candidates, key=lambda p: (-counts[p], p)) if candidates else None

    def observe(self):
        if self._done:
            raise ValueError("run finished; reset before observing")
        return Observation(
            round_id=self._round,
            slot=self._slot,
            clock_s=self._state["clock_s"],
            remaining_blocks=96 - self._slot,
            fatigue=self._state["fatigue"],
            cognitive_fatigue=self._state["cognitive_fatigue"],
            sleep_pressure=self._state["sleep_pressure"],
            last_accuracy=self._last_accuracy,
            repeated_error=self._repeated_error(),
            previous_action=self._previous_action,
            action_streak=self._action_streak,
            blocks_since_full_run=self._blocks_since_full_run,
            allowed_actions=allowed_actions(self._round, self._slot, self._condition),
        )

    def _random(self, stream, position):
        # Per-position, per-slot streams: extra policy draws and probes do not
        # shift later attempts. Agent ID is deliberately absent from the key.
        key = f"{self._seed}:{self._round}:{self._slot}:{stream}:{position}"
        digest = hashlib.blake2b(key.encode("utf8"), digest_size=8).digest()
        return random.Random(int.from_bytes(digest, "big"))

    def _recall(self, stream):
        """Retrieve from encoded traces alone; do not consult the answer key."""
        factor = readiness(self._state)
        recalled, retrieved = [], []
        for i, trace in enumerate(self._trace):
            rng = self._random(stream, i)
            retrieval_draw = rng.random()
            intrusion_draw = rng.random()
            if trace.motion is not None and retrieval_draw < trace.strength * factor:
                recalled.append(trace.motion)
                retrieved.append(True)
                continue
            # An unsuccessful retrieval may omit a position or intrude from a
            # neighboring learned position. A legitimate repeated ID is scored
            # normally by the evaluator, even if reached by intrusion.
            neighbors = [
                self._trace[j].motion
                for j in (i - 1, i + 1)
                if 0 <= j < len(self._trace) and self._trace[j].motion is not None
            ]
            if neighbors and intrusion_draw >= float(COGNITIVE["omission_on_failure"]):
                recalled.append(rng.choice(neighbors))
            else:
                recalled.append(None)
            retrieved.append(False)
        return tuple(recalled), tuple(retrieved)

    def _decay(self, seconds):
        self._trace = [
            replace(t, strength=memory(t.strength, seconds / 3600, t.stability_evidence))
            for t in self._trace
        ]

    def _rate(self, key, *, targeted=False):
        return learning_rate(
            key, len(self._trace), targeted=targeted,
            sleep_pressure=self._state["sleep_pressure"],
        )

    def _credit_stability(self, i):
        """Credit only a successful trace retrieval, before reinforcement."""
        trace = self._trace[i]
        required = int(COGNITIVE["stability_retrievals"])
        minimum = float(COGNITIVE["stability_min_strength"])
        spacing_s = float(COGNITIVE["stability_spacing_h"]) * 3600
        now = self._state["clock_s"]
        if (
            trace.motion is None
            or trace.strength < minimum
            or trace.stability_evidence >= required
            or (trace.last_stability_s is not None
                and now - trace.last_stability_s < spacing_s)
        ):
            return
        self._trace[i] = replace(
            trace, stability_evidence=trace.stability_evidence + 1,
            last_stability_s=now,
        )

    def _encode(self, i, rate):
        # This method is used only when a reference or correction is allowed.
        motion = self._targets[self._round][i]
        trace = self._trace[i]
        if trace.motion != motion:
            trace = Trace(motion)
        self._trace[i] = replace(trace, strength=strengthen(trace.strength, rate))

    def _errors(self, recalled):
        errors = []
        for i, (target, response) in enumerate(
            zip(self._targets[self._round], recalled)
        ):
            if target == response:
                continue
            if response is None:
                kind = "omission"
            elif i > 0 and recalled[i - 1] == response:
                kind = "repeat"
            else:
                kind = "order"
            errors.append(Error(i + 1, kind, CUES[kind]))
        return tuple(errors)

    def _full_attempt(self, action):
        recalled, retrieved = self._recall("trial")
        target = self._targets[self._round]
        errors = self._errors(recalled)
        by_position = {e.position: e.kind for e in errors}
        coach = COACHING[self._slot] if action == "coached" else None
        for i in range(len(target)):
            kind = by_position.get(i + 1)
            if kind is None:
                if retrieved[i]:
                    self._credit_stability(i)
                key = "correct_alpha"
            elif coach and coach["focus"] in (kind, "integration"):
                key = "coached_alpha"
            else:
                key = "feedback_alpha"
            self._encode(i, self._rate(key))
        correct = sum(a == b for a, b in zip(target, recalled))
        feedback = Feedback(
            action=action,
            correct=correct,
            total=len(target),
            errors=errors,
            coach_focus=coach["focus"] if coach else None,
            coach_cue=coach["cue"] if coach else None,
        )
        self._last_accuracy = feedback.accuracy
        self._error_history.append(tuple(e.position for e in errors))
        self._blocks_since_full_run = 0
        return recalled, feedback

    def _target_pair(self):
        position = self._repeated_error()
        if position is None and self._error_history and self._error_history[-1]:
            position = self._error_history[-1][0]
        if position is not None:
            start = max(1, position - 1)
        else:
            start = min(
                range(1, len(self._trace)),
                key=lambda p: (self._pair_counts[p], p),
            )
        self._pair_counts[start] += 1
        return start, start + 1

    def _record_probe(self, name, recalled):
        target = self._targets[self._round]
        correct = sum(a == b for a, b in zip(target, recalled))
        result = ProbeResult(
            self._round,
            self._slot,
            name,
            correct,
            len(target),
            self._state["fatigue"],
            self._state["cognitive_fatigue"],
            self._state["sleep_pressure"],
        )
        self._probes.append(result)
        return result

    def step(self, action):
        """Apply exactly one scheduled block; return only permitted feedback."""
        observation = self.observe()
        if action not in observation.allowed_actions:
            raise ValueError("action outside schedule")

        round_id, slot = self._round, self._slot
        event = EVENTS[round_id, slot]
        before = self._state
        strengths_before = tuple(t.strength for t in self._trace)
        stability_before = tuple(t.stability_evidence for t in self._trace)
        if slot in PROBE_SLOTS and action != "perform":
            recalled_probe, _ = self._recall("probe")
            self._record_probe(PROBE_SLOTS[slot], recalled_probe)

        recalled = feedback = completed_round = None
        if action == "perform":
            # T5 is the single unaided stage attempt. Score before stage load.
            recalled, _ = self._recall("performance")
            measurement = self._record_probe(PROBE_SLOTS[slot], recalled)
            feedback = Feedback(
                action, measurement.correct, measurement.total, self._errors(recalled)
            )
            completed_round = round_id

        self._state = advance(before, round_id, slot, action, schedule=self._condition)
        self._decay(int(event["duration_s"]))

        if action in FULL_ATTEMPTS:
            recalled, feedback = self._full_attempt(action)
        elif action == "observe":
            rate = self._rate("observe_alpha")
            for i in range(len(self._trace)):
                self._encode(i, rate)
        elif action == "targeted":
            pair = self._target_pair()
            rate = self._rate("targeted_alpha", targeted=True)
            for position in pair:
                self._encode(position - 1, rate)
            feedback = Feedback(action, targeted_positions=pair)
        elif action == "recall":
            recalled, retrieved = self._recall("trial")
            rate = self._rate("recall_alpha")
            # No answer key, correction, or accuracy feedback in mental recall.
            for i, success in enumerate(retrieved):
                if success:
                    self._credit_stability(i)
                    trace = self._trace[i]
                    self._trace[i] = replace(trace, strength=strengthen(trace.strength, rate))

        self._blocks.append(
            BlockRecord(
                round_id, slot, action, before["clock_s"], self._state["clock_s"],
                before["fatigue"], self._state["fatigue"],
                before["cognitive_fatigue"], self._state["cognitive_fatigue"],
                before["sleep_pressure"], self._state["sleep_pressure"],
                strengths_before, tuple(t.strength for t in self._trace),
                stability_before, tuple(t.stability_evidence for t in self._trace),
                recalled, feedback,
            )
        )
        if action not in FULL_ATTEMPTS and self._blocks_since_full_run is not None:
            self._blocks_since_full_run += 1
        self._action_streak = (
            self._action_streak + 1 if action == self._previous_action else 1
        )
        self._previous_action = action

        if completed_round is not None:
            if round_id == max(self._targets):
                self._done = True
            else:
                self._round += 1
                self._slot = 0
                self._reset_round()
        else:
            self._slot += 1
        return StepResult(
            None if self._done else self.observe(), feedback, self._done, completed_round
        )

    def evaluation(self):
        """Diagnostics for the runner; unavailable while policies are deciding."""
        if not self._done:
            raise ValueError("evaluation is available only after the run")
        return RunEvaluation(tuple(self._blocks), tuple(self._probes), self._state["clock_s"])
