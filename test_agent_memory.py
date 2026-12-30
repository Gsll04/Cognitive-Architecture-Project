import unittest

from agents.base import Agent, Decision, run
from environment import DanceEnvironment


class Recorder(Agent):
    def __init__(self):
        super().__init__()
        self.calls = []

    def decide(self, observation):
        self.calls.append("decide")
        return Decision("full_run", "rules")

    def learn(self, experience):
        self.calls.append("learn")


class MemoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.agent = Recorder()
        cls.history = run(DanceEnvironment(seed=404), cls.agent)

    def test_every_block_is_recorded(self):
        self.assertEqual(self.agent.memory.episodic.episodes, self.history)

    def test_retrieval_stays_in_round(self):
        for round_id in (1, 4):
            found = self.agent.memory.episodic.recent(round_id)
            self.assertEqual(len(found), 3)
            self.assertTrue(all(e.observation.round_id == round_id for e in found))

    def test_cues_are_stored_per_round(self):
        cues = self.agent.memory.semantic.choreography
        self.assertEqual(sorted(cues), [1, 2, 3, 4])
        for found in cues.values():
            self.assertTrue(found)
            self.assertEqual(len(found), len(set(found)))

    def test_cycle_order(self):
        calls = self.agent.calls
        first = calls.index("decide")
        self.assertEqual(calls[first:first + 4], ["decide", "learn"] * 2)

    def test_agents_do_not_share_memory(self):
        self.assertEqual(Recorder().memory.episodic.episodes, [])


if __name__ == "__main__":
    unittest.main()
