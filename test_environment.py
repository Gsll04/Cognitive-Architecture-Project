"""Shared environment tests; no decision policy or third-party package needed."""

import dataclasses
import unittest
from unittest.mock import patch

import environment as env


def first_four_hours(e):
    for _ in range(8):
        e.step(e.observe().allowed_actions[0])
    return e.observe()


def fixed_run(seed):
    e = env.DanceEnvironment(seed, "fixed")
    observation = e.reset()
    while observation is not None:
        observation = e.step(observation.allowed_actions[0]).observation
    return e.evaluation()


class EnvironmentTests(unittest.TestCase):
    def test_reset_independent_instances(self):
        a, b = env.DanceEnvironment(404), env.DanceEnvironment(404)
        start = a.observe()
        self.assertEqual(start, b.observe())
        self.assertEqual((start.fatigue, start.cognitive_fatigue, start.sleep_pressure),
                         (10, 10, 20))
        a.step("observe")
        self.assertEqual(b.observe(), start)
        self.assertEqual(a.reset(), start)
        self.assertTrue(all(t.strength == 0 and t.motion is None for t in a._trace))

    def test_mandatory_independent_and_coached_blocks(self):
        e = env.DanceEnvironment(404)
        actions = []
        coach_focus = []
        for _ in range(8):
            allowed = e.observe().allowed_actions
            self.assertEqual(len(allowed), 1)
            actions.append(allowed[0])
            result = e.step(allowed[0])
            if allowed[0] == "coached":
                coach_focus.append(result.feedback.coach_focus)
        self.assertEqual(actions, ["observe"] * 2 + ["self_trial"] * 2 + ["coached"] * 4)
        self.assertEqual(coach_focus, ["order", "omission", "repeat", "integration"])
        self.assertEqual(e.observe().clock_s, 4 * 3600)
        self.assertEqual(e.observe().remaining_blocks, 88)
        self.assertEqual(e.observe().allowed_actions, tuple(env.CONFIG["free"]))
        self.assertIsNotNone(e.observe().last_accuracy)

    def test_invalid_action_does_not_mutate(self):
        e = env.DanceEnvironment(404)
        before = e.observe()
        with self.assertRaises(ValueError):
            e.step("sleep")
        self.assertEqual(e.observe(), before)
        self.assertEqual(e._blocks, [])
        self.assertEqual(e._probes, [])

    def test_free_and_fixed_action_contract(self):
        free = env.DanceEnvironment(404, "free")
        fixed = env.DanceEnvironment(404, "fixed")
        self.assertEqual(first_four_hours(free).fatigue, first_four_hours(fixed).fatigue)
        self.assertEqual(fixed.observe().allowed_actions, (env.FIXED[8],))
        self.assertIn("sleep", free.observe().allowed_actions)
        with self.assertRaises(ValueError):
            fixed.step("sleep")

    def test_action_effects_and_sleep_difference(self):
        state = {"clock_s": 14400, "fatigue": 50, "cognitive_fatigue": 50,
                 "sleep_pressure": 50}
        observed = env.advance(state, 1, 8, "observe", schedule="free")
        recalled = env.advance(state, 1, 8, "recall", schedule="free")
        full = env.advance(state, 1, 8, "full_run", schedule="free")
        targeted = env.advance(state, 1, 8, "targeted", schedule="free")
        rest = env.advance(state, 1, 8, "rest", schedule="free")
        sleep = env.advance(state, 1, 8, "sleep", schedule="free")
        for x in (observed, recalled):
            self.assertLess(x["fatigue"], 50)
            self.assertGreater(x["cognitive_fatigue"], 50)
        for x in (full, targeted):
            self.assertGreater(x["fatigue"], 50)
            self.assertGreater(x["cognitive_fatigue"], 50)
        for x in (rest, sleep):
            self.assertLess(x["fatigue"], 50)
            self.assertLess(x["cognitive_fatigue"], 50)
        self.assertGreater(rest["sleep_pressure"], 50)
        self.assertLess(sleep["sleep_pressure"], 50)
        self.assertEqual(rest["sleep_pressure"], observed["sleep_pressure"])
        self.assertTrue(all(x["clock_s"] == 16200
                            for x in (observed, recalled, full, targeted, rest, sleep)))

    def test_fatigue_bounds_and_readiness(self):
        state = {"clock_s": 14400, "fatigue": 99, "cognitive_fatigue": 99,
                 "sleep_pressure": 99}
        full = env.advance(state, 1, 8, "full_run", schedule="free")
        self.assertEqual(full["fatigue"], 100)
        self.assertEqual(full["cognitive_fatigue"], 100)
        self.assertEqual(env.readiness(env.initial()), 1)
        self.assertAlmostEqual(env.readiness({"fatigue": 100,
            "cognitive_fatigue": 100, "sleep_pressure": 100}), 0.4)
        self.assertAlmostEqual(env.readiness({"fatigue": 0,
            "cognitive_fatigue": 100, "sleep_pressure": 0}), 0.75)

    def test_encoding_and_saturating_learning(self):
        e = env.DanceEnvironment(404)
        e.step("observe")
        self.assertTrue(all(t.motion is not None for t in e._trace))
        self.assertTrue(all(t.strength == 0.08 for t in e._trace))
        e.step("observe")
        expected = env.strengthen(env.memory(0.08, 0.5), 0.08)
        self.assertTrue(all(t.strength == expected for t in e._trace))
        self.assertAlmostEqual(env.strengthen(0.4, 0.12), 0.472)
        self.assertEqual(env.strengthen(1, 0.12), 1)

    def test_fixed_practice_budget_and_targeted_rate(self):
        self.assertAlmostEqual(env.learning_rate("observe_alpha", 30), 0.08)
        self.assertAlmostEqual(env.learning_rate("observe_alpha", 60), 0.04)
        self.assertEqual(env.learning_rate("targeted_alpha", 30, targeted=True), 0.25)
        self.assertEqual(env.learning_rate("targeted_alpha", 60, targeted=True), 0.25)

    def test_rest_and_sleep_decay_without_learning(self):
        e = env.DanceEnvironment(404)
        first_four_hours(e)
        for action in ("rest", "sleep"):
            before = tuple(e._trace)
            result = e.step(action)
            self.assertIsNone(result.feedback)
            self.assertEqual(tuple(t.strength for t in e._trace),
                             tuple(env.memory(t.strength, 0.5, t.stability_evidence)
                                   for t in before))
            self.assertEqual(tuple(t.stability_evidence for t in e._trace),
                             tuple(t.stability_evidence for t in before))
        self.assertAlmostEqual(env.memory(1, 48), 0.5)

    def test_targeted_updates_only_selected_pair_and_preserves_accuracy(self):
        e = env.DanceEnvironment(404)
        first_four_hours(e)
        before = tuple(t.strength for t in e._trace)
        last = e.observe().last_accuracy
        result = e.step("targeted")
        pair = result.feedback.targeted_positions
        self.assertEqual(pair[1], pair[0] + 1)
        self.assertIsNone(result.feedback.accuracy)
        self.assertEqual(result.observation.last_accuracy, last)
        for i, trace in enumerate(e._trace, 1):
            decayed = env.memory(before[i - 1], 0.5)
            expected = env.strengthen(decayed, 0.25) if i in pair else decayed
            self.assertAlmostEqual(trace.strength, expected)

    def test_recall_works_without_answer_key_and_gives_no_feedback(self):
        e = env.DanceEnvironment(404)
        first_four_hours(e)
        last = e.observe().last_accuracy
        known = {t.motion for t in e._trace}
        e._targets[1] = ("not-encoded",) * len(e._trace)
        result = e.step("recall")
        self.assertIsNone(result.feedback)
        self.assertEqual(result.observation.last_accuracy, last)
        # Even changing the hidden key cannot change a mental recall response.
        answer = e._blocks[-1].recalled
        self.assertTrue(set(answer) <= known | {None})
        self.assertTrue(all(t.motion in known for t in e._trace))

    def test_probe_is_read_only_and_diagnostics_not_public_during_run(self):
        e = env.DanceEnvironment(404)
        e.step("observe")
        e.step("observe")
        before = e.observe()
        trace_before = tuple(e._trace)
        trial_before = e._recall("trial")
        sample, _ = e._recall("probe")
        e._record_probe("T0", sample)
        self.assertEqual(e.observe(), before)
        self.assertEqual(tuple(e._trace), trace_before)
        self.assertEqual(e._recall("trial"), trial_before)
        with self.assertRaises(ValueError):
            e.evaluation()
        fields = {f.name for f in dataclasses.fields(env.Observation)}
        self.assertTrue(fields.isdisjoint({"target", "memory", "probe", "strength",
                                          "stability_evidence", "last_stability_s"}))

    def test_repeated_error_and_valid_repeated_motion(self):
        e = env.DanceEnvironment(404)
        e._error_history.extend([(2, 5), (2, 5, 7), (5,)])
        self.assertEqual(e._repeated_error(), 5)
        e._targets[1] = ("a", "a", "b", "c")
        errors = e._errors(("a", "a", "a", None))
        self.assertEqual([(x.position, x.kind) for x in errors],
                         [(3, "repeat"), (4, "omission")])

    def test_round_reset_restores_initial_conditions_and_resets_memory(self):
        e = env.DanceEnvironment(404, "fixed")
        while e.observe().slot < 96:
            e.step(e.observe().allowed_actions[0])
        result = e.step("perform")
        stage = e._blocks[-1]
        self.assertEqual(result.completed_round, 1)
        self.assertFalse(result.done)
        obs = result.observation
        self.assertEqual((obs.round_id, obs.slot, obs.remaining_blocks), (2, 0, 96))
        self.assertIsNone(obs.last_accuracy)
        self.assertIsNone(obs.repeated_error)
        self.assertIsNone(obs.previous_action)
        self.assertEqual(obs.clock_s, stage.clock_after_s)
        self.assertEqual((obs.fatigue, obs.cognitive_fatigue, obs.sleep_pressure),
                         (10, 10, 20))
        self.assertEqual(len(e._trace), 40)
        self.assertTrue(all(t == env.Trace() for t in e._trace))

    def test_fixed_control_same_seed_three_independent_runs(self):
        a, b, c = (fixed_run(404) for _ in range(3))
        self.assertEqual(a, b)
        self.assertEqual(a, c)
        self.assertEqual(a.final_clock_s, 691740)
        self.assertEqual(len(a.blocks), 388)
        self.assertEqual(len(a.probes), 24)
        self.assertEqual(len(a.performances), 4)
        self.assertEqual([p.total for p in a.performances], [30, 40, 50, 60])
        for r in range(1, 5):
            first = next(b for b in a.blocks if b.round_id == r and b.slot == 0)
            self.assertEqual((first.fatigue_before, first.cognitive_before, first.sleep_before),
                             (10, 10, 20))
            self.assertTrue(all(v == 0 for v in first.memory_before))
            self.assertTrue(all(v == 0 for v in first.stability_evidence_before))
            measurements = [p for p in a.probes if p.round_id == r]
            self.assertEqual([p.slot for p in measurements], [2, 8, 24, 48, 72, 96])
            self.assertEqual([p.probe for p in measurements],
                             ["T0", "T1", "T2", "T3", "T4", "T5"])
            stage = next(b for b in a.blocks if b.round_id == r and b.slot == 96)
            performance = measurements[-1]
            self.assertEqual(performance.fatigue, stage.fatigue_before)
            self.assertEqual(performance.cognitive_fatigue, stage.cognitive_before)
            self.assertEqual(performance.sleep_pressure, stage.sleep_before)
            self.assertEqual(performance.accuracy, stage.feedback.accuracy)


    def test_logarithmic_sleep_learning_penalty_has_threshold_and_bound(self):
        self.assertEqual(env.learning_efficiency(0), 1)
        self.assertEqual(env.learning_efficiency(65), 1)
        self.assertGreater(env.learning_efficiency(75), env.learning_efficiency(85))
        self.assertGreater(env.learning_efficiency(85), env.learning_efficiency(100))
        self.assertAlmostEqual(env.learning_efficiency(100), 0.65)
        for key in ("observe_alpha", "correct_alpha", "feedback_alpha",
                    "coached_alpha", "recall_alpha", "targeted_alpha"):
            targeted = key == "targeted_alpha"
            normal = env.learning_rate(key, 60, targeted=targeted, sleep_pressure=65)
            sleepy = env.learning_rate(key, 60, targeted=targeted, sleep_pressure=100)
            self.assertAlmostEqual(sleepy, normal * 0.65)
        with self.assertRaises(ValueError):
            env.learning_efficiency(101)

    def test_high_sleep_pressure_limits_actual_encoding(self):
        rested = env.DanceEnvironment(404)
        tired = env.DanceEnvironment(404)
        tired._state["sleep_pressure"] = 100.0
        rested.step("observe")
        tired.step("observe")
        self.assertAlmostEqual(rested._trace[0].strength, 0.08)
        self.assertAlmostEqual(tired._trace[0].strength, 0.08 * 0.65)

    def test_sleep_learning_and_retrieval_are_separate(self):
        e = env.DanceEnvironment(404)
        e._state["sleep_pressure"] = 100
        self.assertAlmostEqual(e._rate("observe_alpha"), 0.052)
        self.assertAlmostEqual(env.readiness(e._state), 0.85)

    def test_stability_needs_strength_spacing_and_six_retrievals(self):
        e = env.DanceEnvironment(404)
        e._trace[0] = env.Trace("known", 0.79)
        e._credit_stability(0)
        self.assertEqual(e._trace[0].stability_evidence, 0)
        e._trace[0] = env.Trace("known", 0.85)
        e._credit_stability(0)
        self.assertEqual(e._trace[0].stability_evidence, 1)
        e._credit_stability(0)
        self.assertEqual(e._trace[0].stability_evidence, 1)
        e._state["clock_s"] = 7199
        e._credit_stability(0)
        self.assertEqual(e._trace[0].stability_evidence, 1)
        for number in range(1, 6):
            e._state["clock_s"] = 7200 * number
            e._credit_stability(0)
            self.assertEqual(e._trace[0].stability_evidence, number + 1)
        e._state["clock_s"] = 7200 * 7
        e._credit_stability(0)
        self.assertEqual(e._trace[0].stability_evidence, 6)

    def test_adaptive_forgetting_is_slower_but_never_permanent(self):
        self.assertEqual([env.trace_half_life(i) for i in range(7)],
                         [48, 60, 72, 84, 96, 108, 120])
        self.assertAlmostEqual(env.memory(1, 48, 0), 0.5)
        self.assertAlmostEqual(env.memory(1, 120, 6), 0.5)
        self.assertGreater(env.memory(0.9, 24, 6), env.memory(0.9, 24, 0))
        self.assertLess(env.memory(0.9, 24, 6), 0.9)
        with self.assertRaises(ValueError):
            env.trace_half_life(7)

    def test_rest_preserves_evidence_but_stable_trace_still_decays(self):
        e = env.DanceEnvironment(404)
        first_four_hours(e)
        motion = e._trace[0].motion
        e._trace[0] = env.Trace(motion, 0.9, 6, 0)
        e.step("rest")
        t = e._trace[0]
        self.assertEqual(t.stability_evidence, 6)
        self.assertEqual(t.last_stability_s, 0)
        self.assertAlmostEqual(t.strength, env.memory(0.9, 0.5, 6))
        self.assertLess(t.strength, 0.9)

    def test_observation_and_targeted_exposure_do_not_credit_stability(self):
        e = env.DanceEnvironment(404)
        first_four_hours(e)
        e._trace = [env.Trace(t.motion, 0.95) for t in e._trace]
        e.step("observe")
        e.step("targeted")
        self.assertTrue(all(t.stability_evidence == 0 for t in e._trace))

    def test_correct_intrusion_does_not_credit_stability(self):
        e = env.DanceEnvironment(404)
        first_four_hours(e)
        target = e._targets[1]
        e._trace = [env.Trace(t.motion, 0.95) for t in e._trace]
        with patch.object(e, "_recall", return_value=(target, (False,) * len(target))):
            feedback = e.step("full_run").feedback
        self.assertEqual(feedback.accuracy, 1.0)
        self.assertTrue(all(t.stability_evidence == 0 for t in e._trace))
        with patch.object(e, "_recall", return_value=(target, (True,) * len(target))):
            e.step("full_run")
        self.assertTrue(all(t.stability_evidence == 1 for t in e._trace))

    def test_mental_retrieval_credits_stability_without_answer_key(self):
        e = env.DanceEnvironment(404)
        first_four_hours(e)
        learned = tuple(t.motion for t in e._trace)
        e._trace = [env.Trace(t.motion, 0.95) for t in e._trace]
        e._targets[1] = ("not-encoded",) * len(learned)
        with patch.object(e, "_recall", return_value=(learned, (True,) * len(learned))):
            result = e.step("recall")
        self.assertIsNone(result.feedback)
        self.assertTrue(all(t.stability_evidence == 1 for t in e._trace))
        self.assertEqual(tuple(t.motion for t in e._trace), learned)

    def test_different_seed_changes_recalled_answers(self):
        a, b = fixed_run(404), fixed_run(505)
        self.assertNotEqual(tuple(x.recalled for x in a.blocks),
                            tuple(x.recalled for x in b.blocks))


if __name__ == "__main__":
    unittest.main()
