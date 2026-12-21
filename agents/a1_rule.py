"""A1: agents/README.md tasarımına göre sabit açık kurallı ajan.

İlk eşleşen kuralda durur ve (kural_kimliği, eylem) ikilisini döndürür.
Kural kimliğinin döndürülmesi, A3 (CoALA + CLARION) üst düzeyiyle
doğrudan uyumluluk sağlar.
"""

from collections import Counter
from dataclasses import dataclass
from typing import Optional, Sequence

from environment import allowed_actions


@dataclass(frozen=True)
class Observation:
    """Ajanın karar anında erişebildiği izinli gözlem bilgileri."""

    fatigue: float                         # F: 0-100
    sleep_pressure: float                  # S: 0-100
    slots_left: int                        # L: Sahneye kalan yarım saat sayısı (95. slotta L=1)
    last_accuracy: Optional[float] = None  # R: Son geri bildirimli tam deneme doğruluğu (0-1)
    recurring_error: Optional[int] = None  # E: Son 3 tam denemede >=2 kez hatalı konum
    prev_action: Optional[str] = None      # Önceki slotta uygulanan eylem
    blocks_since_full_run: int = 0         # Son tam denemeden beri geçen blok sayısı


def compute_recurring_error(recent_error_positions: Sequence[Sequence[int]]) -> Optional[int]:
    """Son üç geri bildirimli tam denemeden E konumunu hesaplar.

    En az 2 deneme gerekir. Aynı konumda en az 2 hata varsa en sık hatalı,
    eşitlikte en küçük konum döndürülür.
    """
    window = list(recent_error_positions)[-3:]
    if len(window) < 2:
        return None

    counts = Counter()
    for trial_errors in window:
        for pos in set(trial_errors):
            counts[pos] += 1

    candidates = [(freq, -pos, pos) for pos, freq in counts.items() if freq >= 2]
    if not candidates:
        return None
    # En yüksek frekans, eşitlikte en küçük konum
    return max(candidates)[2]


class A1RuleAgent:
    """R01-R10 sabit kural tablosunu öncelik sırasıyla uygulayan ajan."""

    name = "A1"

    def evaluate_rules(self, obs: Observation) -> tuple[str, str]:
        """Serbest koşul için ilk eşleşen kuralı ve önerdiği eylemi döndürür."""
        f = obs.fatigue
        s = obs.sleep_pressure
        l = obs.slots_left
        r = obs.last_accuracy
        e = obs.recurring_error
        prev = obs.prev_action

        # 1. R01: S >= 75 -> sleep
        if s >= 75:
            return "R01", "sleep"

        # 2. R02: Önceki eylem sleep ve S > 20 -> sleep
        if prev == "sleep" and s > 20:
            return "R02", "sleep"

        # 3. R03: F >= 80 veya (önceki eylem rest ve F > 55) -> rest
        if f >= 80 or (prev == "rest" and f > 55):
            return "R03", "rest"

        # 4. R04: L = 1 -> recall
        if l == 1:
            return "R04", "recall"

        # 5. R05: R bilinmiyor veya son tam denemeden beri en az 4 blok geçti -> full_run
        if r is None or obs.blocks_since_full_run >= 4:
            return "R05", "full_run"

        # 6. R06: R < 0.50 ve önceki eylem observe değil -> observe
        if r < 0.50 and prev != "observe":
            return "R06", "observe"

        # 7. R07: Önceki eylem observe veya targeted -> full_run
        if prev in ("observe", "targeted"):
            return "R07", "full_run"

        # 8. R08: E var -> targeted
        if e is not None:
            return "R08", "targeted"

        # 9. R09: R >= 0.90 ve önceki eylem recall değil -> recall
        if r >= 0.90 and prev != "recall":
            return "R09", "recall"

        # 10. R10: Diğer bütün durumlar -> full_run
        return "R10", "full_run"

    def select_action(self, obs: Observation, round_id: int, slot: int, *, schedule: str = "free") -> tuple[Optional[str], str]:
        """Ortamın izin verdiği eylemlere göre kural ve eylem seçer."""
        allowed = allowed_actions(round_id, slot, schedule)
        if len(allowed) == 1:
            return None, allowed[0]

        rule_id, action = self.evaluate_rules(obs)
        if action not in allowed:
            raise ValueError(f"{rule_id} kuralının seçtiği '{action}' bu slotta izinli değil: {allowed}")
        return rule_id, action


def verify_readme_examples() -> None:
    """agents/README.md içindeki 5 örnek sınır durumunu doğrular."""
    agent = A1RuleAgent()

    # Örnek 1: F=84, S=76, L=6 -> R01, sleep
    assert agent.evaluate_rules(Observation(fatigue=84, sleep_pressure=76, slots_left=6)) == ("R01", "sleep")

    # Örnek 2: F=30, S=21, prev=sleep -> R02, sleep (S=20 olunca devreden çıkar)
    assert agent.evaluate_rules(Observation(fatigue=30, sleep_pressure=21, slots_left=10, prev_action="sleep")) == ("R02", "sleep")
    assert agent.evaluate_rules(Observation(fatigue=30, sleep_pressure=20, slots_left=10, prev_action="sleep"))[0] != "R02"

    # Örnek 3: F=79, S=60, L=2, R=0.72, E=None, prev=full_run -> R10, full_run
    assert agent.evaluate_rules(
        Observation(fatigue=79, sleep_pressure=60, slots_left=2, last_accuracy=0.72, recurring_error=None, prev_action="full_run", blocks_since_full_run=1)
    ) == ("R10", "full_run")

    # Örnek 4: F=35, S=42, L=8, R=0.70, E=6, prev=full_run -> R08, targeted
    assert agent.evaluate_rules(
        Observation(fatigue=35, sleep_pressure=42, slots_left=8, last_accuracy=0.70, recurring_error=6, prev_action="full_run", blocks_since_full_run=1)
    ) == ("R08", "targeted")

    # Örnek 5: F=35, S=42, L=1, R=0.35 -> R04, recall
    assert agent.evaluate_rules(
        Observation(fatigue=35, sleep_pressure=42, slots_left=1, last_accuracy=0.35, blocks_since_full_run=1)
    ) == ("R04", "recall")

    # E hesaplama testi: son 3 denemede 6. konum 2 kez hatalı
    assert compute_recurring_error([[2, 6], [6, 9], [1]]) == 6
    # Tek denemede E oluşmamalı
    assert compute_recurring_error([[6]]) is None

    print("OK: agents/README.md içindeki tüm A1 örnek durumları ve E hesabı doğrulandı.")


if __name__ == "__main__":
    verify_readme_examples()
