"""A1'in tekrarlanan bir hatada verdiği örnek kararı adım adım yazar."""
from pathlib import Path

from agents.a1_agent import A1Agent
from agents.base import Experience
from environment import DanceEnvironment

SEED = 404


def build_trace(seed: int = SEED) -> str:
    environment, agent = DanceEnvironment(seed=seed), A1Agent()
    obs = environment.reset()
    lines = [f"# A1 process trace (seed {seed})", ""]
    shown = 0
    while obs is not None and shown < 2:
        decision = agent.choose_action(obs)
        retrieved = agent.memory.working.retrieved
        result = environment.step(decision.action)
        agent.update(Experience(obs, decision, result.feedback,
                                result.observation, result.completed_round))
        new = result.observation
        if shown or decision.rule_id == "R08":
            shown += 1
            accuracy = "henüz yok" if obs.last_accuracy is None else f"{obs.last_accuracy:.2f}"
            past = [f"  - slot {e.observation.slot}: {e.decision.action}, "
                    f"hatalı konumlar {[x.position for x in e.feedback.errors]}"
                    for e in retrieved]
            feedback = result.feedback
            outcome = "geri bildirim yok"
            if feedback and feedback.accuracy is not None:
                outcome = (f"doğruluk {feedback.accuracy:.2f}, hatalı konumlar "
                           f"{[x.position for x in feedback.errors]}")
            elif feedback and feedback.targeted_positions:
                outcome = f"çalışılan konumlar {list(feedback.targeted_positions)}"
            lines += [
                f"## Tur {obs.round_id}, slot {obs.slot}", "",
                f"1. **Gözlem:** F={obs.fatigue:.1f}, C={obs.cognitive_fatigue:.1f}, "
                f"S={obs.sleep_pressure:.1f}, kalan blok={obs.remaining_blocks}, "
                f"son doğruluk={accuracy}, tekrarlanan hata={obs.repeated_error}",
                "2. **Bellek erişimi** (episodic, son geri bildirimler):",
                *past,
                f"3. **Karar:** {decision.rule_id or decision.source} ({decision.reason})",
                f"4. **Eylem:** {decision.action}",
                f"5. **Sonuç:** {outcome}; F={new.fatigue:.1f}, "
                f"C={new.cognitive_fatigue:.1f}, S={new.sleep_pressure:.1f}; "
                f"episodic kayıt sayısı={len(agent.memory.episodic.episodes)}", "",
            ]
        obs = new
    return "\n".join(lines)


if __name__ == "__main__":
    path = Path(__file__).with_name("docs") / "PROCESS_TRACE.md"
    path.write_text(build_trace(), encoding="utf-8")
    print(f"yazıldı: {path}")
