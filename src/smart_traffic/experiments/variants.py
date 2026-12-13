"""The variants of Experiment 2 exactly as fixed in docs/experiments/exp2-versuchsplan.md (section 3)."""
from dataclasses import dataclass
from collections.abc import Callable
from pathlib import Path
import random

from smart_traffic.agents.dqn import DQNAgent, DQNConfig, DQNController, features
from smart_traffic.agents.learned import LearnedController
from smart_traffic.agents.q_learning import QLearningAgent
from smart_traffic.agents.state import encode_state, encode_state_wait
from smart_traffic.evaluation.runner import run_episode
from smart_traffic.evaluation.seeds import EPISODE_SEED_RANGE
from smart_traffic.simulation.env import TrafficEnv
from smart_traffic.simulation.intersection import Intersection, SimulationConfig
from smart_traffic.simulation.scenarios import Scenario
from smart_traffic.training.loop import TrainingConfig, train

FAIRNESS_THRESHOLD = 45  # seconds (T)


def fairness_penalty(weight: float) -> Callable[[Intersection], float]:
    """-weight per vehicle that has waited longer than T, per second."""
    return lambda world: -weight * world.count_waiting_longer_than(FAIRNESS_THRESHOLD)


@dataclass(frozen=True)
class TabularVariant:
    name: str
    label: str
    episodes: int
    encoder: Callable
    penalty: float = 0.0
    kind: str = "tabular"

    def config(self) -> TrainingConfig:
        return TrainingConfig(episodes=self.episodes, checkpoints=(0, self.episodes))

    def shaping(self):
        return fairness_penalty(self.penalty) if self.penalty else None

    def controller(self, path: Path, sim: SimulationConfig):
        return LearnedController(QLearningAgent.load(path), sim.min_green, self.encoder)


@dataclass(frozen=True)
class DQNVariant:
    name: str
    label: str
    config: DQNConfig
    kind: str = "dqn"

    @property
    def episodes(self) -> int:
        return self.config.episodes

    def controller(self, path: Path, sim: SimulationConfig):
        return DQNController(DQNAgent.load(path), sim.min_green, sim.max_green, sim.clearance)


VARIANTS = {
    "A": TabularVariant("A", "A · 2000 Episoden", 2000, encode_state),
    "W": TabularVariant("W", "W · sieht Wartezeit", 2000, encode_state_wait),
    "F2": TabularVariant("F2", "F2 · Fairness λ=2", 2000, encode_state_wait, penalty=2.0),
    "F10": TabularVariant("F10", "F10 · Fairness λ=10", 2000, encode_state_wait, penalty=10.0),
    "D": DQNVariant("D", "D · Deep Q-Network", DQNConfig()),
}


def train_tabular(variant: TabularVariant, seed: int, scenarios: dict[str, Scenario], folder: Path,
                  sim: SimulationConfig = SimulationConfig()) -> list[tuple[int, float]]:
    folder.mkdir(parents=True, exist_ok=True)
    result = train(variant.config(), seed, scenarios, sim,
                   on_checkpoint=lambda done, agent: agent.save(folder / f"q_ep{done:04d}.json"),
                   encoder=variant.encoder, shaping=variant.shaping())
    return result.curve


def _dqn_greedy_wait(agent: DQNAgent, scenario: Scenario, seeds, sim: SimulationConfig) -> float:
    controller = DQNController(agent, sim.min_green, sim.max_green, sim.clearance)
    saved = agent.epsilon
    waits = [run_episode(controller, scenario, s, sim).mean_wait for s in seeds]
    agent.epsilon = saved
    return sum(waits) / len(waits)


def train_dqn(variant: DQNVariant, seed: int, scenarios: dict[str, Scenario], folder: Path,
              sim: SimulationConfig = SimulationConfig(), log: Callable[[str], None] = print
              ) -> list[tuple[int, float]]:
    """Same episode protocol as the tabular training: random scenario per episode, ±15 % jitter, episode seeds
    from the training range, greedy curve on the validation seeds 1000–1002 every 10 episodes."""
    folder.mkdir(parents=True, exist_ok=True)
    c, base = variant.config, TrainingConfig()
    rng = random.Random(seed)
    names = sorted(scenarios)
    agent = DQNAgent(c, seed=seed)
    decay = max(int(c.episodes * c.epsilon_fraction) - 1, 1)
    curve = [(0, _dqn_greedy_wait(agent, scenarios[base.eval_scenario], base.eval_seeds, sim))]
    agent.save(folder / "q_ep0000.json")
    for episode in range(c.episodes):
        agent.epsilon = max(c.epsilon_end, c.epsilon_start + (c.epsilon_end - c.epsilon_start) * episode / decay)
        scenario = scenarios[rng.choice(names)].jittered(rng, base.jitter)
        env = TrafficEnv(scenario, sim)
        obs, _ = env.reset(rng.randrange(*EPISODE_SEED_RANGE))
        x = features(obs, sim.min_green, sim.max_green, sim.clearance)
        truncated = False
        while not truncated:
            action = agent.act(x)
            obs, reward, _, truncated, _ = env.step(action)
            x2 = features(obs, sim.min_green, sim.max_green, sim.clearance)
            agent.observe(x, action, reward, x2)
            x = x2
        done = episode + 1
        if done % base.eval_every == 0 or done == c.episodes:
            curve.append((done, _dqn_greedy_wait(agent, scenarios[base.eval_scenario], base.eval_seeds, sim)))
            log(f"  D Lauf {seed}: Episode {done}/{c.episodes}, Greedy-Wartezeit {curve[-1][1]:.2f} s")
    agent.save(folder / f"q_ep{c.episodes:04d}.json")
    return curve
