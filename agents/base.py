"""A1, A2 ve A3'ün ortak arayüzü."""
from abc import ABC, abstractmethod
from dataclasses import dataclass

from environment import Feedback, Observation


@dataclass(frozen=True)
class Decision:
    action: str
    source: str                  # "forced", "rules", "q", "hybrid"
    rule_id: str | None = None   # örn. "R01"
    reason: str = ""


@dataclass(frozen=True)
class Experience:
    observation: Observation
    decision: Decision
    feedback: Feedback | None
    next_observation: Observation | None
    completed_round: int | None


class Agent(ABC):
    def choose_action(self, observation: Observation) -> Decision:
        allowed = observation.allowed_actions
        if len(allowed) == 1:  # zorunlu veya sabit plan
            return Decision(allowed[0], "forced")
        decision = self.decide(observation)
        if decision.action not in allowed:
            raise ValueError(f"izinsiz eylem: {decision.action}")
        return decision

    @abstractmethod
    def decide(self, observation: Observation) -> Decision:
        """Yalnızca serbest karar bloklarında çağrılır."""

    def update(self, experience: Experience) -> None:
        """Bellek / öğrenme güncellemesi. Gerekmiyorsa boş kalır."""


def run(environment, agent: Agent) -> list[Experience]:
    """Gözlem -> karar -> eylem -> geri bildirim -> güncelleme."""
    observation = environment.reset()
    history = []
    while observation is not None:
        decision = agent.choose_action(observation)
        result = environment.step(decision.action)
        experience = Experience(observation, decision, result.feedback,
                                result.observation, result.completed_round)
        agent.update(experience)
        history.append(experience)
        observation = result.observation
    return history
