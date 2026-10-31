"""Run one episode with a controller and collect metrics that include still-waiting vehicles."""
from dataclasses import asdict, dataclass
from math import ceil

from smart_traffic.simulation.env import TrafficEnv
from smart_traffic.simulation.intersection import SimulationConfig
from smart_traffic.simulation.scenarios import Scenario


@dataclass(frozen=True)
class EpisodeMetrics:
    mean_wait: float
    total_wait: int
    p95_wait: float
    lane_max_wait: tuple[int, int, int, int]
    guard_interventions: int
    departed: int
    residual_queue: int
    arrived: int
    # per approach (Nord, Süd, Ost, West): summed waits of all vehicles that arrived there, still-waiting ones
    # included, and how many arrived; sum(lane_total_wait) == total_wait, sum(lane_arrived) == arrived
    lane_total_wait: tuple[int, int, int, int]
    lane_arrived: tuple[int, int, int, int]

    def as_dict(self) -> dict:
        return asdict(self)


def run_episode(controller, scenario: Scenario, seed: int,
                sim: SimulationConfig = SimulationConfig()) -> EpisodeMetrics:
    env = TrafficEnv(scenario, sim)
    obs, _ = env.reset(seed)
    terminated = truncated = False
    while not (terminated or truncated):
        obs, _, terminated, truncated, _ = env.step(controller.act(obs))
    world = env.intersection
    waits = sorted(world.all_waits())
    return EpisodeMetrics(
        mean_wait=world.total_wait / world.arrived if world.arrived else 0.0,
        total_wait=world.total_wait,
        p95_wait=float(waits[ceil(0.95 * len(waits)) - 1]) if waits else 0.0,
        lane_max_wait=tuple(world.lane_max_wait),
        guard_interventions=world.guard_interventions,
        departed=world.departed,
        residual_queue=sum(world.queues),
        arrived=world.arrived,
        lane_total_wait=tuple(world.lane_wait),
        lane_arrived=tuple(left + queued for left, queued in zip(world.lane_departed, world.queues)))
