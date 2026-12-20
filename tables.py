import json

from motion import ROOT, write


def make():
    cfg = {
        "version": 2,
        "seed": 404,
        "step_min": 30,
        "free": ["observe", "full_run", "targeted", "recall", "rest", "sleep"],
        "round_weights": [0.15, 0.20, 0.25, 0.40],
        "minimum": 70,
        "final_minimum": 65,
        "seats": 2,
        "fatigue_warning": 70,
        "sleep_warning": 65,
        "max_timing_error_ms": 500,
        "max_pose_error": 1.0,
        "max_fatigue_penalty": 0.35,
        "max_sleep_penalty": 0.25,
        "session_start_hour": 9,
        "max_anxiety_penalty": 0.10,
        "show_fatigue_per_min": 2,
        "show_sleep_event": 1,
        "max_overwork_penalty": 0.20,
        "confidence_rate": 0.2,
        "motivation_rate": 0.06,
        "anxiety_rate": 0.25,
        "sleep_bonus_cap": 0.08,
        "transfer_cap": 0.15,
        "interference_cap": 0.08,
    }
    (ROOT / "data/config.json").write_text(json.dumps(cfg, indent=2) + "\n")
    names = ["A1", "A2", "A3", "B1", "B2", "B3"]
    write(
        "agents",
        "id cohort profile model",
        [
            (
                a,
                "comparison" if a[0] == "A" else "audition",
                [
                    "neutral",
                    "neutral",
                    "neutral",
                    "ambitious",
                    "experienced",
                    "planner",
                ][i],
                ["rules", "implicit"][i] if i < 2 else "coala_clarion",
            )
            for i, a in enumerate(names)
        ],
    )
    write(
        "personality_profiles",
        "id ambition planning persistence risk_tolerance rest_priority",
        [
            (a, 0.85 if a == "B1" else 0.5, 0.85 if a == "B3" else 0.5, 0.5, 0.5, 0.5)
            for a in names
        ],
    )
    write(
        "profile_variants",
        "id ambition planning persistence risk_tolerance rest_priority motivation confidence anxiety_sensitivity error_awareness motor_prior",
        [
            ("B1", 0.85, 0.45, 0.8, 0.65, 0.4, 0.85, 0.6, 0.55, 0.55, 0.50),
            ("B2", 0.55, 0.50, 0.55, 0.50, 0.50, 0.70, 0.75, 0.40, 0.65, 0.75),
            ("B3", 0.65, 0.85, 0.60, 0.35, 0.65, 0.75, 0.60, 0.45, 0.80, 0.50),
        ],
    )
    write(
        "cognitive_parameters",
        "id wm_chunks learning_rate exploration half_life_h error_awareness",
        [(a, 4, 0.15, 0.10, 48, 0.60) for a in names],
    )
    write(
        "physical_parameters",
        "id motor_prior fatigue load_factor recovery_factor overwork_min",
        [(a, 0.75 if a == "B2" else 0.5, 10, 1, 1, 90) for a in names],
    )
    write(
        "sleep_parameters",
        "id sleep_pressure awake_tau_h asleep_tau_h consolidation_rate",
        [(a, 20, 18, 4, 0.012) for a in names],
    )
    write(
        "emotional_parameters",
        "id motivation confidence anxiety anxiety_sensitivity",
        [(a, 0.70, 0.55, 0.15, 0.5) for a in names],
    )
    write(
        "actions",
        "action fatigue_delta active_min supervised",
        [
            ("observe", -3, 0, 0),
            ("self_trial", 5, 15, 0),
            ("coached", 4, 12, 1),
            ("full_run", 7, 20, 0),
            ("targeted", 5, 15, 0),
            ("recall", -2, 0, 0),
            ("rest", -9, 0, 0),
            ("sleep", -8, 0, 0),
            ("perform", 0, 0, 0),
        ],
    )
    write(
        "jury_criteria",
        "metric weight unit",
        [
            ("order", 0.35, "position"),
            ("pose", 0.30, "torso"),
            ("timing", 0.20, "ms"),
            ("continuity", 0.15, "transition"),
        ],
    )
    errors = [
        ("order", "wrong_position", "show_first_mismatch", "rehearse_pair"),
        ("omission", "missing_step", "show_missing", "recall_chunk"),
        ("repeat", "extra_duplicate", "mark_duplicate", "rehearse_pair"),
        ("pose", "joint_deviation", "demonstrate_largest_joint_error", "slow_replay"),
        ("timing", "onset_offset", "show_time_offset", "count_beats"),
        ("continuity", "unexpected_pause", "show_cut", "rehearse_pair"),
        ("direction", "reversed_side", "show_orientation", "mirror_check"),
    ]
    write("error_types", "code trigger", [(x, y) for x, y, _, _ in errors])
    write(
        "feedback_rules", "code cue next_practice", [(x, z, w) for x, _, z, w in errors]
    )
    write("round_context", "round stakes", [(1, 0.25), (2, 0.45), (3, 0.65), (4, 0.9)])
    conditions = [
        (
            "architecture",
            "A",
            "policy",
            "rules|implicit|coala_clarion",
            "order",
            "fixed",
        ),
        ("selection", "B", "profile", "single|combined", "acceptance_rate", "free"),
        ("forgetting", "AB", "half_life_h", "24|48|96|off", "retention", "fixed"),
        (
            "sleep",
            "AB",
            "consolidation_rate",
            "0|0.006|0.012|0.018",
            "retention",
            "fixed",
        ),
        ("motivation", "B", "motivation_rate", "0|0.06", "practice_min", "free"),
        ("confidence", "B", "confidence_rate", "0|0.2", "calibration_error", "free"),
        ("anxiety", "B", "max_anxiety_penalty", "0|0.05|0.1", "pose", "fixed"),
        ("feedback", "AB", "feedback_mode", "none|every_third|each", "order", "fixed"),
        ("transfer", "AB", "transfer_cap", "0|0.15", "familiar_gain", "fixed"),
        ("monitoring", "B", "monitoring", "off|on", "targeted_min", "free"),
        ("overwork", "AB", "max_overwork_penalty", "0|0.1|0.2", "pose", "blocked"),
        ("capacity", "AB", "wm_chunks", "3|4|6", "order", "fixed"),
        (
            "interference",
            "AB",
            "interference_cap",
            "0|0.08",
            "competing_error",
            "fixed",
        ),
        ("threshold", "B", "minimum", "65|70|75", "acceptance_rate", "replay"),
        ("automaticity", "A", "load_chunks", "0|2", "dual_task_cost", "fixed"),
        ("self_regulation", "AB", "schedule", "fixed|free", "score", "both"),
    ]
    write(
        "experiment_conditions",
        "experiment cohort factor levels primary_metric schedule repetitions",
        [(*c, 30) for c in conditions],
    )
    write("seeds", "replicate seed", [(i + 1, 404 + 101 * i) for i in range(30)])

    def control(t):
        hour = (9 + t / 2) % 24
        if hour >= 23 or hour < 7:
            return "sleep"
        if t >= 94:
            return "rest"
        return [
            "observe",
            "targeted",
            "full_run",
            "rest",
            "recall",
            "targeted",
            "full_run",
            "rest",
        ][t % 8]

    write("fixed_plan", "slot action", [(t, control(t)) for t in range(8, 96)])
    # Matched counts within each waking period: stack active blocks to exercise overload.
    blocked = {t: control(t) for t in range(8, 96)}
    for lo, hi in [(8, 28), (44, 76), (92, 96)]:
        actions = sorted(
            [control(t) for t in range(lo, hi)],
            key=lambda a: a not in ("targeted", "full_run"),
        )
        blocked.update(dict(enumerate(actions, lo)))
    write("blocked_plan", "slot action", sorted(blocked.items()))
    write(
        "probes",
        "probe round_scope slot timing measure",
        [
            ("baseline", "all", 2, "before", "order"),
            ("after_coaching", "all", 7, "after", "order"),
            ("pre_sleep", "fixed", 28, "before", "retention"),
            ("post_sleep", "fixed", 44, "before", "retention"),
            ("transfer", "2-4", 2, "before", "familiar_gain"),
            ("show", "all", 96, "during", "score"),
        ],
    )
    logs = {
        "sessions": "action reason active_min",
        "decisions": "trial step chosen_motion decision_source confidence rule_id retrievals",
        "feedback": "trial step target_motion error_type pose_error timing_ms cue reward",
        "memory": "trial step memory_type key old_value new_value",
        "performances": "order pose timing continuity score",
        "selection": "weighted_total final_score status",
        "emotion_logs": "motivation confidence anxiety success",
        "sleep_logs": "action sleep_pressure continuous_sleep_min bonus",
        "fatigue_logs": "fatigue continuous_active_min readiness",
        "forgetting_logs": "memory_id hours strength_before strength_after",
        "transfer_logs": "src dst prior_strength applied_gain competing_loss",
        "metacognition_logs": "predicted observed calibration_error strategy target_motion",
        "probes": "probe condition value",
    }
    for name, fields in logs.items():
        p = ROOT / "logs" / (name + ".csv")
        if not p.exists():
            p.write_text(
                ",".join(
                    ("run_id seed experiment level agent round slot " + fields).split()
                )
                + "\n"
            )


if __name__ == "__main__":
    make()
