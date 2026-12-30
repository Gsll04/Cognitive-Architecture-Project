from dataclasses import dataclass

from agents.base import Agent, Decision, Experience
from agents.q_learning import QLearningCore, State, discretize_state
from environment import Observation


@dataclass
class DecisionRecord:
    """Store the details of a single decision made by the agent."""
    action: str
    source: str  # "explore" | "implicit" | "agree" | "explicit" | "fixed"
    rule_id: str | None = None
    explicit_action: str | None = None
    implicit_action: str | None = None
    confidence_before: float | None = None
    confidence_after: float | None = None
    reward: float = 0.0
    td_error: float | None = None
    reason: str = ""


class A2Agent(Agent):
    """Agent that uses Q-learning (implicit learning) to choose actions."""

    def __init__(
        self,
        alpha: float = 0.15,
        gamma: float = 0.98,
        epsilon: float = 0.10,
        seed: int = 0,
    ) -> None:
        super().__init__()
        self.core = QLearningCore(alpha=alpha, gamma=gamma, epsilon=epsilon, seed=seed)
        self.core.q_table = self.memory.procedural.q_values

        self._last_free_state: State | None = None
        self._last_free_action: str | None = None
        self._last_free_full_run_acc: float | None = None
        self._pending_reward = 0.0
        self._last_free_record: DecisionRecord | None = None
        self.last_record: DecisionRecord | None = None

    def reset(self, seed: int | None = None) -> None:
        """Clear all learned values and round data."""
        self.core.reset(seed=seed)
        self.core.q_table = self.memory.procedural.q_values
        self.reset_round()
        self.last_record = None

    def reset_round(self) -> None:
        """Clear round data while keeping the learned Q-table."""
        self._last_free_state = None
        self._last_free_action = None
        self._last_free_full_run_acc = None
        self._pending_reward = 0.0
        self._last_free_record = None

    def decide(self, observation: Observation) -> Decision:
        """Choose an action for a free decision block."""
        state = discretize_state(observation)
        implicit_action = self.core.best_action(state, observation.allowed_actions)
        action, explored = self.core.choose_action(state, observation.allowed_actions)
        if not explored:
            implicit_action = action

        reason = "epsilon_explore" if explored else "max_q"
        self._last_free_state = state
        self._last_free_action = action
        self.last_record = DecisionRecord(
            action=action,
            source="explore" if explored else "implicit",
            implicit_action=implicit_action,
            reason=reason,
        )
        self._last_free_record = self.last_record
        return Decision(action=action, source="q", reason=reason)

    def learn(self, experience: Experience) -> None:
        """Update the Q-table using the outcome of the taken action."""
        obs = experience.observation
        action = experience.decision.action
        feedback = experience.feedback
        next_obs = experience.next_observation
        completed_round = experience.completed_round

        # Forced / fixed block: only handle terminal reward at round end
        if experience.decision.source == "forced":
            if completed_round is None:
                return
            if feedback is None or feedback.accuracy is None:
                self.reset_round()
                return

            if self._last_free_state is not None and self._last_free_action is not None:
                reward = self._pending_reward + feedback.accuracy
                delta = self.core.update(
                    state=self._last_free_state,
                    action=self._last_free_action,
                    reward=reward,
                    terminal=True,
                )
                record = self._last_free_record
                if record is not None:
                    record.reward = reward
                    record.td_error = delta
                    record.reason = "terminal_performance"
            self.reset_round()
            return

        # Free block: immediate reward is delta in full_run accuracy within the round
        reward = 0.0
        if action == "full_run" and feedback is not None and feedback.accuracy is not None:
            if self._last_free_full_run_acc is not None:
                reward = feedback.accuracy - self._last_free_full_run_acc
            self._last_free_full_run_acc = feedback.accuracy

        # Last free block: wait for the performance and update only once
        if next_obs is not None and next_obs.remaining_blocks == 0:
            self._pending_reward = reward
            if self.last_record is not None:
                self.last_record.reward = reward
            return

        state = discretize_state(obs)
        next_state = discretize_state(next_obs) if next_obs is not None else None
        next_allowed = next_obs.allowed_actions if next_obs is not None else ()

        delta = self.core.update(
            state=state,
            action=action,
            reward=reward,
            next_state=next_state,
            next_allowed_actions=next_allowed,
            terminal=False,
        )

        if self.last_record is not None:
            self.last_record.reward = reward
            self.last_record.td_error = delta