"""Training loop: jittered scenarios, linear epsilon schedule, greedy learning curve."""
from collections.abc import Callable
from dataclasses import dataclass
import random

from smart_traffic.agents.learned import LearnedController
from smart_traffic.agents.q_learning import QLearningAgent
from smart_traffic.agents.state import encode_state
from smart_traffic.evaluation.runner import run_episode
from smart_traffic.evaluation.seeds import EPISODE_SEED_RANGE
from smart_traffic.simulation.env import TrafficEnv
from smart_traffic.simulation.intersection import SimulationConfig
from smart_traffic.simulation.scenarios import Scenario


@dataclass(frozen=True)
class TrainingConfig:
    episodes: int = 500
    alpha: float = 0.1
    gamma: float = 0.98
    epsilon_start: float = 1.0
    epsilon_end: float = 0.05
    jitter: float = 0.15
    checkpoints: tuple[int, ...] = (0, 50, 500)
    eval_every: int = 10
    eval_scenario: str = "rushhour_ns"
    eval_seeds: tuple[int, ...] = (1000, 1001, 1002)


@dataclass
class TrainingResult:
    agent: QLearningAgent
    curve: list[tuple[int, float]]  # (completed episodes, mean wait of the greedy policy)


def epsilon_at(config: TrainingConfig, episode: int) -> float:
    fraction = episode / max(config.episodes - 1, 1)
    return config.epsilon_start + (config.epsilon_end - config.epsilon_start) * fraction


def evaluate(agent: QLearningAgent, config: TrainingConfig, scenario: Scenario,
             sim: SimulationConfig, seed: int, encoder=encode_state) -> float:
    """Greedy mean wait with a separate agent, so evaluation never touches the training RNG."""
    probe = QLearningAgent(alpha=config.alpha, gamma=config.gamma, epsilon=0.0, seed=seed)
    probe.q = agent.q
    controller = LearnedController(probe, sim.min_green, encoder)
    waits = [run_episode(controller, scenario, s, sim).mean_wait for s in config.eval_seeds]
    return sum(waits) / len(waits)


def run_training_episode(agent: QLearningAgent, scenario: Scenario, seed: int,
                         sim: SimulationConfig, encoder=encode_state, shaping=None) -> None:
    """`encoder` and `shaping` (extra reward from the intersection after each step) default to Lauf 1."""
    env = TrafficEnv(scenario, sim)
    obs, _ = env.reset(seed)
    state = encoder(obs, sim.min_green)
    terminated = truncated = False
    while not (terminated or truncated):
        action = agent.act(state)
        obs, reward, terminated, truncated, _ = env.step(action)
        if shaping is not None:
            reward += shaping(env.intersection)
        next_state = encoder(obs, sim.min_green)
        agent.update(state, action, reward, next_state, terminated=terminated)
        state = next_state


def train(config: TrainingConfig, seed: int, scenarios: dict[str, Scenario],
          sim: SimulationConfig = SimulationConfig(),
          on_checkpoint: Callable[[int, QLearningAgent], None] | None = None,
          encoder=encode_state, shaping=None) -> TrainingResult:
    rng = random.Random(seed)
    names = sorted(scenarios)
    agent = QLearningAgent(alpha=config.alpha, gamma=config.gamma,
                           epsilon=epsilon_at(config, 0), seed=seed)
    curve = []

    def after(done: int) -> None:
        if on_checkpoint and done in config.checkpoints:
            on_checkpoint(done, agent)
        if done % config.eval_every == 0 or done == config.episodes:
            curve.append((done, evaluate(agent, config, scenarios[config.eval_scenario], sim, seed, encoder)))

    after(0)
    for episode in range(config.episodes):
        agent.epsilon = epsilon_at(config, episode)
        scenario = scenarios[rng.choice(names)].jittered(rng, config.jitter)
        run_training_episode(agent, scenario, rng.randrange(*EPISODE_SEED_RANGE), sim, encoder, shaping)
        after(episode + 1)
    return TrainingResult(agent, curve)
