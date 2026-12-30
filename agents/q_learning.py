import random
from collections import Counter
from environment import CONFIG, Observation 

State = tuple[bool, bool, bool, str, bool]

def discretize_state(obs: Observation) -> State:
    """Convert a raw observation into a simplified, discrete state tuple."""
    fatigue_high = (
        obs.fatigue >= CONFIG["fatigue_warning"]
        or obs.cognitive_fatigue >= CONFIG["cognitive_warning"]
    )
    sleep_high = obs.sleep_pressure >= CONFIG["sleep_warning"]
    is_final_4 = obs.remaining_blocks <= 4

    acc = obs.last_accuracy
    if acc is None:
        acc_bin = "unknown"
    elif acc < 0.50:
        acc_bin = "low"
    elif acc < 0.90:
        acc_bin = "mid"
    else:
        acc_bin = "high"

    has_repeated_error = obs.repeated_error is not None
    return (fatigue_high, sleep_high, is_final_4, acc_bin, has_repeated_error)   


class QLearningCore:
    """Tabular Q-learning agent with epsilon-greedy action selection."""

    def __init__(
            self,
            alpha: float = 0.15,
            gamma: float = 0.98,
            epsilon: float = 0.10,
            seed: int = 0,
    ) -> None:
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon 
        self._seed = seed
        self._rng = random.Random(seed)
        self.q_table: dict[tuple[State, str], float] = {}
        self.visits: Counter[State] = Counter()

    def reset(self, seed: int | None = None) -> None:
        if seed is not None:
            self._seed = seed
        self._rng = random.Random(self._seed)
        self.q_table.clear()
        self.visits.clear()

    def get_q(self, state: State, action: str) -> float:
        return self.q_table.get((state, action), 0.0)

    def best_action(self, state: State, allowed_actions: tuple[str, ...]) -> str:
        max_q = max(self.get_q(state,a) for a in allowed_actions)
        candidates = [a for a in allowed_actions if self.get_q(state, a) == max_q]
        return self._rng.choice(candidates)

    def choose_action(
            self, state: State, allowed_actions: tuple[str, ...]
    ) -> tuple[str, bool]:
        self.visits[state] += 1
        if self._rng.random() < self.epsilon:
            return self._rng.choice(allowed_actions), True
        return self.best_action(state, allowed_actions), False

    def update(
            self,
            state: State,
            action: str,
            reward: float,
            next_state: State | None = None,
            next_allowed_actions: tuple[str, ...] = (),
            terminal: bool = False,
    ) -> float:
        current_q = self.get_q(state, action)
        if terminal or next_state is None or not next_allowed_actions:
            next_max_q = 0.0
        else:
            next_max_q = max(self.get_q(next_state, a) for a in next_allowed_actions)

        target = reward + self.gamma * next_max_q
        delta = target - current_q
        self.q_table[(state, action)] = current_q + self.alpha * delta        
        return delta