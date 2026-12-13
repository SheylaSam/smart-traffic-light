"""Deep Q-Network (Experiment 2, Variante D): small MLP in numpy, experience replay and a target network.

Follows the DQN algorithm of the lecture (Woche 9) and Mnih et al. (2015): transitions go into a replay buffer,
minibatches are sampled at random to break the correlation between consecutive steps, and the TD targets come
from a separate target network that is copied from the online network every `target_every` environment steps.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path

try:
    import numpy as np
except ImportError:  # numpy is optional: pip install -e ".[exp2]"
    np = None

from smart_traffic.simulation.intersection import Observation

N_FEATURES = 7


def features(obs: Observation, min_green: int, max_green: int = 60, clearance: int = 3) -> np.ndarray:
    """The information of the tabular state, unrounded and relative to the green axis."""
    g, r = 2 * obs.green_axis, 2 * (1 - obs.green_axis)
    q = obs.queues
    return np.array([q[g] / 20, q[g + 1] / 20, q[r] / 20, q[r + 1] / 20,
                     min(obs.green_elapsed, max_green) / max_green, float(obs.green_elapsed < min_green),
                     obs.clearance_remaining / clearance], dtype=np.float64)


@dataclass(frozen=True)
class DQNConfig:
    episodes: int = 300
    hidden: int = 64
    gamma: float = 0.98
    learning_rate: float = 5e-4
    buffer_size: int = 50_000
    batch_size: int = 64
    train_every: int = 4
    warmup: int = 5_000
    target_every: int = 2_000
    epsilon_start: float = 1.0
    epsilon_end: float = 0.05
    epsilon_fraction: float = 0.6  # share of the episodes over which epsilon falls linearly
    reward_scale: float = 0.1
    huber_delta: float = 1.0


class MLP:
    """Two hidden ReLU layers, linear output; Adam optimiser. Weights as a list of numpy arrays."""

    def __init__(self, n_in: int, hidden: int, n_out: int, rng: np.random.Generator):
        def layer(a, b):  # He initialisation
            return rng.normal(0.0, np.sqrt(2.0 / a), size=(a, b)), np.zeros(b)
        self.params = [*layer(n_in, hidden), *layer(hidden, hidden), *layer(hidden, n_out)]
        self.m = [np.zeros_like(p) for p in self.params]
        self.v = [np.zeros_like(p) for p in self.params]
        self.t = 0

    def forward(self, x: np.ndarray, keep: bool = False):
        w1, b1, w2, b2, w3, b3 = self.params
        z1 = x @ w1 + b1
        h1 = np.maximum(z1, 0.0)
        z2 = h1 @ w2 + b2
        h2 = np.maximum(z2, 0.0)
        out = h2 @ w3 + b3
        return (out, (x, z1, h1, z2, h2)) if keep else out

    def gradients(self, x: np.ndarray, grad_out: np.ndarray) -> list[np.ndarray]:
        """Backpropagation of dL/d(out) = grad_out to all parameters."""
        _, (x, z1, h1, z2, h2) = self.forward(x, keep=True)
        w1, b1, w2, b2, w3, b3 = self.params
        g_w3, g_b3 = h2.T @ grad_out, grad_out.sum(0)
        d2 = (grad_out @ w3.T) * (z2 > 0)
        g_w2, g_b2 = h1.T @ d2, d2.sum(0)
        d1 = (d2 @ w2.T) * (z1 > 0)
        g_w1, g_b1 = x.T @ d1, d1.sum(0)
        return [g_w1, g_b1, g_w2, g_b2, g_w3, g_b3]

    def step(self, x: np.ndarray, grad_out: np.ndarray, lr: float,
             beta1: float = 0.9, beta2: float = 0.999, eps: float = 1e-8) -> None:
        grads = self.gradients(x, grad_out)
        self.t += 1
        for i, g in enumerate(grads):
            self.m[i] = beta1 * self.m[i] + (1 - beta1) * g
            self.v[i] = beta2 * self.v[i] + (1 - beta2) * g * g
            m_hat = self.m[i] / (1 - beta1 ** self.t)
            v_hat = self.v[i] / (1 - beta2 ** self.t)
            self.params[i] -= lr * m_hat / (np.sqrt(v_hat) + eps)

    def copy_from(self, other: "MLP") -> None:
        self.params = [p.copy() for p in other.params]


class DQNAgent:
    def __init__(self, config: DQNConfig = DQNConfig(), seed: int = 0, buffers: bool = True):
        if np is None:
            raise ImportError('Variante D braucht numpy: pip install -e ".[exp2]"')
        self.config = config
        self.rng = np.random.default_rng(seed)
        self.online = MLP(N_FEATURES, config.hidden, 2, self.rng)
        self.target = MLP(N_FEATURES, config.hidden, 2, self.rng)
        self.target.copy_from(self.online)
        n = config.buffer_size if buffers else 0  # a loaded agent only decides, it never learns
        self.s = np.zeros((n, N_FEATURES))
        self.a = np.zeros(n, dtype=np.int64)
        self.r = np.zeros(n)
        self.s2 = np.zeros((n, N_FEATURES))
        self.size = self.pos = self.steps = 0
        self.epsilon = config.epsilon_start

    def q_values(self, x: np.ndarray) -> tuple[float, float]:
        q = self.online.forward(x[None, :])[0]
        return float(q[0]), float(q[1])

    def act(self, x: np.ndarray, training: bool = True) -> int:
        if training and self.rng.random() < self.epsilon:
            return int(self.rng.integers(2))
        q0, q1 = self.q_values(x)
        return int(q1 > q0)  # ties hold green

    def observe(self, x: np.ndarray, action: int, reward: float, x2: np.ndarray) -> None:
        """Store one transition, train every `train_every` steps after the warm-up, sync the target network."""
        c = self.config
        i = self.pos
        self.s[i], self.a[i], self.r[i], self.s2[i] = x, action, reward * c.reward_scale, x2
        self.pos = (self.pos + 1) % c.buffer_size
        self.size = min(self.size + 1, c.buffer_size)
        self.steps += 1
        if self.size >= c.warmup and self.steps % c.train_every == 0:
            self._learn()
        if self.steps % c.target_every == 0:
            self.target.copy_from(self.online)

    def _learn(self) -> None:
        c = self.config
        idx = self.rng.integers(0, self.size, size=c.batch_size)
        s, a, r, s2 = self.s[idx], self.a[idx], self.r[idx], self.s2[idx]
        # Episodes end by a time limit only (truncation), so every target bootstraps.
        target = r + c.gamma * self.target.forward(s2).max(axis=1)
        q = self.online.forward(s)
        err = q[np.arange(c.batch_size), a] - target
        huber = np.clip(err, -c.huber_delta, c.huber_delta)  # gradient of the Huber loss
        grad = np.zeros_like(q)
        grad[np.arange(c.batch_size), a] = huber / c.batch_size
        self.online.step(s, grad, c.learning_rate)

    def save(self, path: str | Path) -> None:
        data = {"config": asdict(self.config), "params": [p.tolist() for p in self.online.params]}
        Path(path).write_text(json.dumps(data), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "DQNAgent":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        agent = cls(DQNConfig(**data["config"]), seed=0, buffers=False)
        agent.online.params = [np.array(p) for p in data["params"]]
        agent.target.copy_from(agent.online)
        agent.epsilon = 0.0
        return agent


class DQNController:
    """Greedy controller around a trained network, usable wherever a controller is expected."""

    def __init__(self, agent: DQNAgent, min_green: int, max_green: int = 60, clearance: int = 3):
        self.agent, self.min_green, self.max_green, self.clearance = agent, min_green, max_green, clearance

    def act(self, observation: Observation) -> int:
        return self.agent.act(features(observation, self.min_green, self.max_green, self.clearance), training=False)

    def q_values(self, observation: Observation) -> tuple[float, float]:
        return self.agent.q_values(features(observation, self.min_green, self.max_green, self.clearance))
