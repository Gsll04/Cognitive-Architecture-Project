import random
from collections.abc import Callable

from agents.a2_agent import DecisionRecord
from agents.base import Agent, Decision, Experience
from agents.q_learning import QLearningCore, State, discretize_state
from environment import Observation

ExplicitFn = Callable[[Observation], tuple[str, str]]
# (observation, recent experiences) -> suggested action name, or None
LlmFn = Callable[[Observation, tuple], str | None]


class A3Agent(Agent):
    """CLARION-based hybrid agent combining explicit rules and Q-learning."""

    def __init__(
        self,
        explicit_fn: ExplicitFn,
        alpha: float = 0.15,
        gamma: float = 0.98,
        epsilon: float = 0.10,
        conf_init: float = 0.50,
        conf_step: float = 0.05,
        conf_min: float = 0.10,
        conf_max: float = 0.90,
        seed: int = 0,
        llm_fn: LlmFn | None = None,
    ) -> None:
        super().__init__()
        self.explicit_fn = explicit_fn
        self.llm_fn = llm_fn
        self.core = QLearningCore(alpha=alpha, gamma=gamma, epsilon=epsilon, seed=seed)
        self.core.q_table = self.memory.procedural.q_values

        self.conf_init = conf_init
        self.conf_step = conf_step
        self.conf_min = conf_min
        self.conf_max = conf_max
        self._seed = seed
        self._conf_rng = random.Random(seed + 1)

        self.rule_confidence: dict[str, float] = {}
        self._last_free_state: State | None = None
        self._last_free_action: str | None = None
        self._last_free_full_run_acc: float | None = None
        self._last_disagreed_explicit: tuple[str, float] | None = None
        self._pending_reward = 0.0
        self._last_free_record: DecisionRecord | None = None
        self.last_record: DecisionRecord | None = None

    def reset(self, seed: int | None = None) -> None:
        """Clear all learned values, rule confidences, and round data."""
        if seed is not None:
            self._seed = seed
        self.core.reset(seed=self._seed)
        self.core.q_table = self.memory.procedural.q_values
        self._conf_rng = random.Random(self._seed + 1)
        self.rule_confidence.clear()
        self.reset_round()
        self.last_record = None

    def reset_round(self) -> None:
        """Clear round-scoped tracking while preserving Q-values and confidences."""
        self._last_free_state = None
        self._last_free_action = None
        self._last_free_full_run_acc = None
        self._pending_reward = 0.0
        self._last_disagreed_explicit = None
        self._last_free_record = None

    def _get_confidence(self, rule_id: str) -> float:
        return self.rule_confidence.get(rule_id, self.conf_init)

    def _ask_llm(self, observation: Observation) -> str | None:
        """Return the LLM suggestion, or None if there is no LLM or it fails."""
        if self.llm_fn is None:
            return None
        try:
            return self.llm_fn(observation, self.memory.working.retrieved)
        except Exception:
            return None

    def decide(
        self,
        observation: Observation,
        llm_action: str | None = None,
    ) -> Decision:
        """Choose an action by combining explicit rules, Q-values, and optional LLM."""
        self._last_disagreed_explicit = None
        state = discretize_state(observation)
        rule_id, explicit_action = self.explicit_fn(observation)
        conf = self._get_confidence(rule_id)

        self.core.visits[state] += 1
        implicit_action = self.core.best_action(state, observation.allowed_actions)

        if self.core._rng.random() < self.core.epsilon:
            action = self.core._rng.choice(observation.allowed_actions)
            source = "explore"
            reason = "epsilon_explore"
        elif explicit_action == implicit_action:
            action = explicit_action
            source = "agree"
            reason = "explicit_implicit_agree"
        else:
            # The LLM is consulted only when the two levels disagree
            if llm_action is None:
                llm_action = self._ask_llm(observation)

            if llm_action in (explicit_action, implicit_action):
                action = llm_action
                source = "explicit" if action == explicit_action else "implicit"
                reason = f"llm_tiebreak={llm_action}"
            elif self._conf_rng.random() < conf:
                action = explicit_action
                source = "explicit"
                reason = "rule_confidence_win"
            else:
                action = implicit_action
                source = "implicit"
                reason = "q_value_win"

            if reason == "rule_confidence_win":
                self._last_disagreed_explicit = (rule_id, conf)

        self._last_free_state = state
        self._last_free_action = action
        self.last_record = DecisionRecord(
            action=action,
            source=source,
            rule_id=rule_id,
            explicit_action=explicit_action,
            implicit_action=implicit_action,
            confidence_before=conf,
            confidence_after=conf,
            reason=reason,
        )
        self._last_free_record = self.last_record
        return Decision(action=action, source="hybrid", rule_id=rule_id, reason=reason)

    def _update_confidence(self, delta: float, *, clear: bool = True) -> float | None:
        if self._last_disagreed_explicit is None:
            return None

        rule_id, conf_before = self._last_disagreed_explicit
        clipped_delta = max(-1.0, min(1.0, delta))
        conf_after = max(
            self.conf_min,
            min(self.conf_max, conf_before + self.conf_step * clipped_delta),
        )
        self.rule_confidence[rule_id] = conf_after
        if clear:
            self._last_disagreed_explicit = None
        else:
            self._last_disagreed_explicit = (rule_id, conf_after)
        return conf_after

    def learn(self, experience: Experience) -> None:
        """Update Q-values and (when applicable) rule confidence."""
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
                conf_after = self._update_confidence(delta, clear=True)
                record = self._last_free_record
                if record is not None:
                    record.reward = reward
                    record.td_error = delta
                    if conf_after is not None:
                        record.confidence_after = conf_after
                    record.reason = "terminal_performance"
            self.reset_round()
            return

        # Free block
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
        conf_after = self._update_confidence(delta, clear=False)

        if self.last_record is not None:
            self.last_record.reward = reward
            self.last_record.td_error = delta
            if conf_after is not None:
                self.last_record.confidence_after = conf_after