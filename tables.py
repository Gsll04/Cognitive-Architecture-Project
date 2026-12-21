"""Shared experiment inputs only. Strategy proposals are documented in agents/README.md."""

import json

from motion import ROOT, write

LOGS = {
    "sessions": "action source rule_id explicit_action implicit_action confidence_before confidence_after reward td_error reason fatigue_before fatigue_after sleep_before sleep_after",
    "decisions": "trial step recalled_motion",
    "feedback": "trial step error_type cue",
    "memory": "step strength_before strength_after",
    "probes": "probe correct total accuracy",
    "performances": "correct total accuracy fatigue sleep_pressure",
}


def make():
    cfg = {
        "free": ["observe", "full_run", "targeted", "recall", "rest", "sleep"],
        "fatigue_warning": 70,
        "sleep_warning": 65,
        "max_fatigue_penalty": 0.35,
        "max_sleep_penalty": 0.25,
        "show_fatigue_per_min": 2,
        "show_sleep_event": 1,
    }
    (ROOT / "data/config.json").write_text(
        json.dumps(cfg, indent=2) + "\n", encoding="utf8"
    )
    write(
        "agents",
        "id strategy",
        [("A1", "rules"), ("A2", "implicit"), ("A3", "coala_clarion")],
    )
    write("physical_parameters", "initial_fatigue", [(10,)])
    write(
        "sleep_parameters", "initial_pressure awake_tau_h asleep_tau_h", [(20, 18, 4)]
    )
    write("cognitive_parameters", "wm_chunks half_life_h", [(4, 48)])
    write(
        "actions",
        "action fatigue_delta",
        [
            ("observe", -3),
            ("self_trial", 5),
            ("coached", 4),
            ("full_run", 7),
            ("targeted", 5),
            ("recall", -2),
            ("rest", -9),
            ("sleep", -8),
        ],
    )
    write(
        "coaching",
        "slot focus cue",
        [
            (4, "order", "show_first_mismatch"),
            (5, "omission", "show_missing"),
            (6, "repeat", "mark_duplicate"),
            (7, "integration", "retry_and_compare"),
        ],
    )
    write(
        "error_types",
        "code trigger",
        [
            ("order", "wrong_motion"),
            ("omission", "empty_position"),
            ("repeat", "unintended_repetition"),
        ],
    )
    write(
        "feedback_rules",
        "code cue",
        [
            ("order", "show_first_mismatch"),
            ("omission", "show_missing"),
            ("repeat", "mark_duplicate"),
        ],
    )
    write(
        "experiment_conditions",
        "experiment schedule metric",
        [("architecture", "free", "order"), ("control", "fixed", "order")],
    )
    write("seeds", "replicate seed", [(i + 1, 404 + 101 * i) for i in range(30)])
    write(
        "probes",
        "probe slot timing",
        [
            (f"T{i}", t, "during" if t == 96 else "before")
            for i, t in enumerate([2, 8, 24, 48, 72, 96])
        ],
    )

    def fixed(slot):
        hour = (9 + slot / 2) % 24
        if hour >= 23 or hour < 7:
            return "sleep"
        if slot >= 94:
            return "rest"
        return (
            "observe",
            "targeted",
            "full_run",
            "rest",
            "recall",
            "targeted",
            "full_run",
            "rest",
        )[slot % 8]

    write("fixed_plan", "slot action", [(t, fixed(t)) for t in range(8, 96)])
    (ROOT / "logs").mkdir(exist_ok=True)
    for name, fields in LOGS.items():
        path = ROOT / "logs" / f"{name}.csv"
        if not path.exists():
            path.write_text(
                ("run_id round slot " + fields).replace(" ", ",") + "\n",
                encoding="utf8",
            )


if __name__ == "__main__":
    make()
