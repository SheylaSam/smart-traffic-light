"""Tabular learner. State encoding and training orchestration are separate."""
from collections import defaultdict
from collections.abc import Hashable
import json
from pathlib import Path
import random


class QLearningAgent:
    def __init__(self, alpha: float = 0.1, gamma: float = 0.99,
                 epsilon: float = 0.1, seed: int = 42):
        if not (0 < alpha <= 1 and 0 <= gamma <= 1 and 0 <= epsilon <= 1):
            raise ValueError("Invalid learning parameters")
        self.alpha, self.gamma, self.epsilon = alpha, gamma, epsilon
        self.q = defaultdict(lambda: [0.0, 0.0])
        self.rng = random.Random(seed)

    def act(self, state: Hashable, training: bool = True) -> int:
        if training and self.rng.random() < self.epsilon:
            return self.rng.randrange(2)
        values = self.q_values(state)
        best = max(values)
        return self.rng.choice([a for a, value in enumerate(values) if value == best])

    def q_values(self, state: Hashable) -> tuple[float, float]:
        """Read-only lookup: unknown states are neither stored nor created."""
        return tuple(self.q.get(state, (0.0, 0.0)))

    def update(self, state: Hashable, action: int, reward: float,
               next_state: Hashable, terminated: bool = False) -> None:
        # A time-limit truncation is not necessarily a terminal MDP state.
        target = reward if terminated else reward + self.gamma * max(self.q[next_state])
        self.q[state][action] += self.alpha * (target - self.q[state][action])

    def save(self, path: str | Path) -> None:
        data = {"alpha": self.alpha, "gamma": self.gamma, "epsilon": self.epsilon,
                "q": [{"state": list(state), "values": values}
                      for state, values in sorted(self.q.items())]}
        Path(path).write_text(json.dumps(data), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "QLearningAgent":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        agent = cls(alpha=data["alpha"], gamma=data["gamma"], epsilon=data["epsilon"])
        for entry in data["q"]:
            agent.q[tuple(entry["state"])] = list(entry["values"])
        return agent
