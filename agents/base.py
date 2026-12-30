"""A1, A2 ve A3'ün ortak arayüzü."""
from abc import ABC, abstractmethod
from dataclasses import dataclass

from agents.memory import Memory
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
    def __init__(self):
        self.memory = Memory()  # her bağımsız koşu için yeni ajan

    def choose_action(self, observation: Observation) -> Decision:
        working = self.memory.working
        if working.observation and working.observation.round_id != observation.round_id:
            working.last_feedback = None
        working.observation = observation
        working.retrieved = self.memory.episodic.recent(observation.round_id)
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
        """Sonucu belleğe yazar, sonra öğrenmeyi çalıştırır."""
        self.memory.episodic.add(experience)
        if experience.feedback is not None:
            self.memory.working.last_feedback = experience.feedback
            self.memory.semantic.add_cues(experience.observation.round_id,
                                          experience.feedback)
        self.learn(experience)

    def learn(self, experience: Experience) -> None:
        """A2/A3 öğrenmesi buraya. A1 için boş kalır."""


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
