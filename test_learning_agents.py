import unittest

from agents.a2_agent import A2Agent
from agents.a3_agent import A3Agent
from agents.base import Decision, Experience
from agents.q_learning import QLearningCore, discretize_state
from environment import Feedback, Observation

FREE_ACTIONS = ("observe", "full_run", "targeted", "recall", "rest", "sleep")


def make_obs(
    *,
    round_id: int = 1,
    slot: int = 8,
    remaining_blocks: int = 88,
    fatigue: float = 20.0,
    cognitive_fatigue: float = 20.0,
    sleep_pressure: float = 25.0,
    last_accuracy: float | None = 0.70,
    repeated_error: int | None = None,
    allowed_actions: tuple[str, ...] = FREE_ACTIONS,
) -> Observation:
    """Create a mock Observation for unit testing without running the full environment."""
    return Observation(
        round_id=round_id,
        slot=slot,
        clock_s=slot * 1800,
        remaining_blocks=remaining_blocks,
        fatigue=fatigue,
        cognitive_fatigue=cognitive_fatigue,
        sleep_pressure=sleep_pressure,
        last_accuracy=last_accuracy,
        repeated_error=repeated_error,
        previous_action="full_run",
        action_streak=1,
        blocks_since_full_run=1,
        allowed_actions=allowed_actions,
    )


def make_exp(
    obs: Observation,
    decision: Decision,
    feedback: Feedback | None = None,
    next_obs: Observation | None = None,
    completed_round: int | None = None,
) -> Experience:
    """Create an Experience object compatible with Agent.update()."""
    return Experience(
        observation=obs,
        decision=decision,
        feedback=feedback,
        next_observation=next_obs,
        completed_round=completed_round,
    )


class TestQLearningCore(unittest.TestCase):
    """Unit tests for state discretization, Q-table updates, and resets."""

    def test_discretize_state_thresholds(self):
        # Verify exact boundary values map to the expected discrete state flags.
        obs = make_obs(
            fatigue=70.0,
            cognitive_fatigue=10.0,
            sleep_pressure=65.0,
            remaining_blocks=4,
            last_accuracy=None,
            repeated_error=3,
        )
        self.assertEqual(discretize_state(obs), (True, True, True, "unknown", True))

        # Values just below physical/sleep thresholds; cognitive fatigue hits its threshold.
        obs2 = make_obs(
            fatigue=69.9,
            cognitive_fatigue=65.0,
            sleep_pressure=64.9,
            remaining_blocks=5,
            last_accuracy=0.90,
            repeated_error=None,
        )
        self.assertEqual(discretize_state(obs2), (True, False, False, "high", False))

    def test_q_update_formula_and_reset(self):
        # Verify TD error calculation, Q-value update, and full core reset.
        core = QLearningCore(alpha=0.15, gamma=0.98, epsilon=0.0, seed=42)
        s = (False, False, False, "mid", False)
        ns = (False, False, False, "high", False)
        core.q_table[(ns, "sleep")] = 0.5

        delta = core.update(
            state=s,
            action="full_run",
            reward=0.2,
            next_state=ns,
            next_allowed_actions=("full_run", "sleep"),
            terminal=False,
        )
        expected_delta = (0.2 + 0.98 * 0.5) - 0.0
        self.assertAlmostEqual(delta, expected_delta)
        self.assertAlmostEqual(core.get_q(s, "full_run"), 0.15 * expected_delta)

        core.reset(seed=42)
        self.assertEqual(core.q_table, {})
        self.assertEqual(len(core.visits), 0)


class TestA2Agent(unittest.TestCase):
    """Unit tests for the implicit Q-learning agent (A2)."""

    def test_valid_action_and_round_vs_full_reset(self):
        # Ensure actions are allowed, Q-table shares procedural memory, and resets behave properly.
        agent = A2Agent(seed=10, epsilon=0.0)
        self.assertIs(agent.core.q_table, agent.memory.procedural.q_values)

        obs = make_obs()
        decision = agent.choose_action(obs)
        self.assertIn(decision.action, obs.allowed_actions)
        self.assertEqual(decision.source, "q")

        state = discretize_state(obs)
        agent.core.q_table[(state, "sleep")] = 0.8
        agent.reset_round()
        self.assertAlmostEqual(agent.core.get_q(state, "sleep"), 0.8)

        agent.reset(seed=10)
        self.assertEqual(agent.core.get_q(state, "sleep"), 0.0)
        self.assertIs(agent.core.q_table, agent.memory.procedural.q_values)

    def test_fixed_block_skips_update(self):
        # Forced or fixed-schedule blocks must not trigger policy updates.
        agent = A2Agent(seed=1, epsilon=0.0)
        fixed_obs = make_obs(slot=0, allowed_actions=("observe",))
        decision = agent.choose_action(fixed_obs)
        self.assertEqual(decision.action, "observe")
        self.assertEqual(decision.source, "forced")

        agent.update(make_exp(fixed_obs, decision, None, make_obs(slot=1)))
        self.assertEqual(agent.core.q_table, {})

    def test_terminal_reward_updates_last_free_record(self):
        # Terminal reward after performance must attach to the last free decision record.
        agent = A2Agent(seed=7, epsilon=0.0)
        free_obs = make_obs(slot=95, remaining_blocks=1)
        free_decision = agent.choose_action(free_obs)
        self.assertEqual(free_decision.source, "q")
        free_record = agent.last_record

        perf_obs = make_obs(slot=96, remaining_blocks=0, allowed_actions=("perform",))
        perf_decision = agent.choose_action(perf_obs)
        self.assertEqual(perf_decision.source, "forced")

        fb = Feedback(action="perform", correct=8, total=10)
        agent.update(make_exp(perf_obs, perf_decision, fb, None, completed_round=1))

        self.assertAlmostEqual(free_record.reward, 0.8)
        self.assertIsNotNone(free_record.td_error)
        self.assertEqual(free_record.reason, "terminal_performance")


class TestA3Agent(unittest.TestCase):
    """Unit tests for the CLARION-based hybrid agent (A3)."""

    def _dummy_a1(self, obs: Observation) -> tuple[str, str]:
        """Stub explicit rule policy returning a fixed rule ID and action."""
        return ("R01", "sleep")

    def test_agree_when_explicit_equals_implicit(self):
        # Record source as 'agree' when explicit and implicit levels recommend the same action.
        agent = A3Agent(explicit_fn=self._dummy_a1, epsilon=0.0, seed=5)
        self.assertIs(agent.core.q_table, agent.memory.procedural.q_values)

        obs = make_obs()
        state = discretize_state(obs)
        agent.core.q_table[(state, "sleep")] = 1.0

        decision = agent.choose_action(obs)
        self.assertEqual(decision.action, "sleep")
        self.assertEqual(decision.source, "hybrid")
        self.assertEqual(decision.rule_id, "R01")
        self.assertEqual(agent.last_record.source, "agree")
        self.assertEqual(agent.last_record.rule_id, "R01")

    def test_works_without_llm_and_ignores_invalid_llm(self):
        # Invalid LLM suggestions should be ignored so A3 falls back cleanly.
        agent = A3Agent(explicit_fn=self._dummy_a1, epsilon=0.0, seed=5)
        obs = make_obs()
        state = discretize_state(obs)
        agent.core.q_table[(state, "full_run")] = 1.0

        decision = agent.decide(obs, llm_action="invalid_move")
        self.assertIn(decision.action, ("sleep", "full_run"))
        self.assertNotIn("llm_tiebreak", agent.last_record.reason)

    def test_confidence_not_updated_on_llm_tiebreak(self):
        # Rule confidence must remain unchanged when LLM resolves the disagreement.
        agent = A3Agent(explicit_fn=self._dummy_a1, epsilon=0.0, seed=5)
        obs = make_obs()
        state = discretize_state(obs)
        agent.core.q_table[(state, "full_run")] = 1.0

        decision = agent.decide(obs, llm_action="sleep")
        self.assertEqual(decision.action, "sleep")
        self.assertEqual(agent.last_record.reason, "llm_tiebreak=sleep")

        fb = Feedback(action="sleep")
        agent.update(make_exp(obs, decision, fb, make_obs(slot=9)))
        self.assertEqual(agent.rule_confidence, {})

    def test_confidence_updates_on_rule_win_and_terminal_updates_free_record(self):
        # The last free step is updated once, after the performance result.
        agent = A3Agent(
            explicit_fn=self._dummy_a1,
            epsilon=0.0,
            conf_init=1.0,  # ensure explicit always wins on disagreement
            conf_step=0.05,
            conf_min=0.10,
            conf_max=0.90,
            seed=5,
        )
        free_obs = make_obs(slot=95, remaining_blocks=1)
        state = discretize_state(free_obs)
        agent.core.q_table[(state, "full_run")] = 1.0
        agent.core.q_table[(state, "sleep")] = 0.5

        free_decision = agent.choose_action(free_obs)
        self.assertEqual(free_decision.action, "sleep")
        self.assertEqual(free_decision.source, "hybrid")
        self.assertEqual(agent.last_record.reason, "rule_confidence_win")
        free_record = agent.last_record

        agent.update(
            make_exp(
                free_obs,
                free_decision,
                None,
                make_obs(slot=96, remaining_blocks=0, allowed_actions=("perform",)),
            )
        )
        # No update before the performance result arrives.
        self.assertEqual(agent.rule_confidence, {})
        self.assertAlmostEqual(agent.core.get_q(state, "sleep"), 0.5)

        perf_obs = make_obs(slot=96, remaining_blocks=0, allowed_actions=("perform",))
        perf_decision = agent.choose_action(perf_obs)
        self.assertEqual(perf_decision.source, "forced")
        self.assertIsNone(perf_decision.rule_id)

        fb = Feedback(action="perform", correct=0, total=10)
        agent.update(make_exp(perf_obs, perf_decision, fb, None, completed_round=1))

        # Exactly one update: Q = 0.5 + 0.15 * (0 - 0.5)
        self.assertAlmostEqual(agent.core.get_q(state, "sleep"), 0.425)
        self.assertAlmostEqual(free_record.confidence_after, 0.90)
        self.assertEqual(free_record.reason, "terminal_performance")

        # Full reset must clear both rule confidence and Q-table.
        agent.reset(seed=5)
        self.assertEqual(agent.rule_confidence, {})
        self.assertEqual(agent.core.q_table, {})
        self.assertIs(agent.core.q_table, agent.memory.procedural.q_values)

    def test_llm_fn_is_used_in_normal_cycle(self):
        # choose_action must reach the LLM when the two levels disagree.
        agent = A3Agent(self._dummy_a1, epsilon=0.0, llm_fn=lambda obs, history, allowed: {"action": "sleep"})
        obs = make_obs()
        agent.core.q_table[(discretize_state(obs), "full_run")] = 1.0
        self.assertEqual(agent.choose_action(obs).action, "sleep")
        self.assertEqual(agent.last_record.reason, "llm_tiebreak=sleep")
        self.assertEqual((agent.llm_calls, agent.llm_used_count), (1, 1))

    def test_llm_error_falls_back(self):
        def broken(obs, history, allowed):
            raise TimeoutError

        agent = A3Agent(self._dummy_a1, epsilon=0.0, llm_fn=broken)
        obs = make_obs()
        agent.core.q_table[(discretize_state(obs), "full_run")] = 1.0
        self.assertIn(agent.choose_action(obs).action, ("sleep", "full_run"))
        self.assertEqual(agent.llm_fallback_count, 1)


if __name__ == "__main__":
    unittest.main()