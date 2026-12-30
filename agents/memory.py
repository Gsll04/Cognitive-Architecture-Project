"""CoALA bellek bileşenleri.

Hareket belleği (öğrenme/unutma) environment.py içindedir, burada tekrarlanmaz.
Ajan yalnızca izinli gözlem ve geri bildirimi saklar.
"""
from dataclasses import dataclass, field

ACTIONS = {
    "observe": "referans diziyi izle",
    "full_run": "diziyi baştan sona dene, geri bildirim al",
    "targeted": "hatalı geçişi çalış",
    "recall": "diziyi zihinden hatırla",
    "rest": "dinlen",
    "sleep": "uyu",
}


@dataclass
class WorkingMemory:
    """Şu an: mevcut durum, son geri bildirim, geri çağrılan deneyimler."""
    goal: str = "48. saatte hareket sırasını doğru hatırlamak"
    observation: object = None
    last_feedback: object = None
    retrieved: tuple = ()


@dataclass
class EpisodicMemory:
    """Geçmiş: kararlar, algılanan hatalar ve sonuçlar."""
    episodes: list = field(default_factory=list)

    def add(self, experience):
        self.episodes.append(experience)

    def recent(self, round_id, limit=3):
        """Bu turdaki geri bildirimli son deneyimler (eski turun dizisi farklı)."""
        found = [e for e in self.episodes
                 if e.feedback is not None and e.observation.round_id == round_id]
        return tuple(found[-limit:])


@dataclass
class SemanticMemory:
    """Bilgi: görev, eylemlerin anlamı, ortam kuralları."""
    actions: dict = field(default_factory=lambda: dict(ACTIONS))
    facts: tuple = (
        "Her karar 30 dakikalık bir bloktur.",
        "Sahne 48. saattedir ve ertelenemez.",
        "Her turda dizi ve hareket belleği yenilenir.",
    )
    # tur -> ajana sunulan koreografi ipuçları (eğitmen ve hata geri bildirimi)
    choreography: dict = field(default_factory=dict)

    def add_cues(self, round_id, feedback):
        cues = [feedback.coach_cue] + [error.cue for error in feedback.errors]
        known = self.choreography.setdefault(round_id, [])
        for cue in cues:
            if cue and cue not in known:
                known.append(cue)


@dataclass
class ProceduralMemory:
    """Nasıl yapılır: A1 kuralları, A2 eylem değerleri, A3 ikisi."""
    rules: tuple = ()
    q_values: dict = field(default_factory=dict)


@dataclass
class Memory:
    working: WorkingMemory = field(default_factory=WorkingMemory)
    episodic: EpisodicMemory = field(default_factory=EpisodicMemory)
    semantic: SemanticMemory = field(default_factory=SemanticMemory)
    procedural: ProceduralMemory = field(default_factory=ProceduralMemory)
