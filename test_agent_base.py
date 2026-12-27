import unittest

from agents.base import Agent, Decision, run
from environment import DanceEnvironment


class AlwaysRest(Agent):
    def decide(self, observation):
        return Decision("rest", "rules")


class Invalid(Agent):
    def decide(self, observation):
        return Decision("dance", "rules")


class AgentBaseTest(unittest.TestCase):
    def test_full_run(self):
        history = run(DanceEnvironment(seed=404), AlwaysRest())
        self.assertEqual(len(history), 388)
        self.assertEqual(sum(e.decision.source == "rules" for e in history), 352)
        self.assertIsNone(history[-1].next_observation)

    def test_invalid_action(self):
        with self.assertRaises(ValueError):
            run(DanceEnvironment(seed=404), Invalid())


if __name__ == "__main__":
    unittest.main()
