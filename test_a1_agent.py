import unittest

from agents.a1_agent import A1Agent, explicit_rule
from agents.a3_agent import A3Agent
from agents.base import run
from environment import DanceEnvironment, Observation


def obs(**changes):
    values = dict(round_id=1, slot=40, clock_s=0, remaining_blocks=20,
                  fatigue=30, cognitive_fatigue=30, sleep_pressure=30,
                  last_accuracy=0.7, repeated_error=None,
                  previous_action="full_run", action_streak=1,
                  blocks_since_full_run=0,
                  allowed_actions=("observe", "full_run", "targeted",
                                   "recall", "rest", "sleep"))
    values.update(changes)
    return Observation(**values)


class A1Test(unittest.TestCase):
    def test_each_rule(self):
        cases = {
            "R01": dict(sleep_pressure=75, fatigue=90),
            "R02": dict(sleep_pressure=21, previous_action="sleep"),
            "R03": dict(fatigue=60, previous_action="rest"),
            "R04": dict(remaining_blocks=1, last_accuracy=0.3),
            "R05": dict(last_accuracy=None),
            "R06": dict(last_accuracy=0.49),
            "R07": dict(previous_action="targeted", repeated_error=6),
            "R08": dict(repeated_error=6),
            "R09": dict(last_accuracy=0.90),
            "R10": dict(),
        }
        for rule_id, changes in cases.items():
            with self.subTest(rule_id):
                self.assertEqual(explicit_rule(obs(**changes))[0], rule_id)

    def test_wake_up_boundary(self):
        state = obs(sleep_pressure=20, previous_action="sleep")
        self.assertNotEqual(explicit_rule(state)[0], "R02")

    def test_full_runs_are_reproducible(self):
        first = run(DanceEnvironment(seed=404), A1Agent())
        second = run(DanceEnvironment(seed=404), A1Agent())
        self.assertEqual([e.decision for e in first], [e.decision for e in second])

    def test_works_with_a3(self):
        history = run(DanceEnvironment(seed=404), A3Agent(explicit_rule, seed=1))
        self.assertEqual(len(history), 388)


if __name__ == "__main__":
    unittest.main()
