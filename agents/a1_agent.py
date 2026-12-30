"""A1: sabit açık kurallar (agents/README.md, R01-R10)."""
import json
from pathlib import Path

from agents.base import Agent, Decision
from environment import Observation

CONFIG = json.loads(Path(__file__).with_name("a1_config.json").read_text(encoding="utf-8"))


def explicit_rule(obs: Observation, config: dict = CONFIG) -> tuple[str, str]:
    """İlk uyan kuralı döndürür: (kural, eylem). A3 de bunu kullanır."""
    c = config
    F, C, S = obs.fatigue, obs.cognitive_fatigue, obs.sleep_pressure
    R, E, prev = obs.last_accuracy, obs.repeated_error, obs.previous_action

    if S >= c["sleep_start"]:
        return "R01", "sleep"
    if prev == "sleep" and S > c["sleep_stop"]:
        return "R02", "sleep"
    still_tired = F > c["fatigue_resume"] or C > c["cognitive_resume"]
    if F >= c["fatigue_high"] or C >= c["cognitive_high"] or (prev == "rest" and still_tired):
        return "R03", "rest"
    if obs.remaining_blocks == 1:
        return "R04", "recall"
    if R is None or (obs.blocks_since_full_run is not None
                     and obs.blocks_since_full_run >= c["full_run_gap"]):
        return "R05", "full_run"
    if R < c["accuracy_low"] and prev != "observe":
        return "R06", "observe"
    if prev in ("observe", "targeted"):
        return "R07", "full_run"
    if E is not None:
        return "R08", "targeted"
    if R >= c["accuracy_high"] and prev != "recall":
        return "R09", "recall"
    return "R10", "full_run"


REASONS = {
    "R01": "uyku baskısı yüksek",
    "R02": "uykuya devam",
    "R03": "yorgunluk yüksek",
    "R04": "sahneden önceki son blok",
    "R05": "güncel geri bildirim gerekli",
    "R06": "dizinin çoğu hatalı",
    "R07": "çalışma sonrası yeniden sınama",
    "R08": "aynı konumda tekrarlanan hata",
    "R09": "başarılı diziyi koruma",
    "R10": "varsayılan tam prova",
}


class A1Agent(Agent):
    def __init__(self, config: dict = CONFIG):
        super().__init__()
        self.config = config
        self.memory.procedural.rules = tuple(REASONS)

    def decide(self, observation: Observation) -> Decision:
        rule_id, action = explicit_rule(observation, self.config)
        return Decision(action, "rules", rule_id, REASONS[rule_id])
