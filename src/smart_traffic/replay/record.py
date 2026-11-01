"""Record an episode second by second so a replay can be played back without simulating."""
from smart_traffic.simulation.env import TrafficEnv
from smart_traffic.simulation.intersection import Intersection, SimulationConfig
from smart_traffic.simulation.scenarios import Scenario

SIGNAL_LABELS = ("Grün Nord/Süd", "Grün Ost/West", "Gelb Nord/Süd", "Gelb Ost/West", "Alle Rot")


def signal_code(intersection: Intersection) -> int:
    """Signal of the last simulated second: green axis, one yellow second, then all red."""
    if intersection.last_phase == "green":
        return intersection.last_axis
    first_clearance_second = intersection.clearance_remaining == intersection.config.clearance - 1
    return 2 + intersection.last_axis if first_clearance_second else 4


def record_episode(controller, scenario: Scenario, seed: int, sim: SimulationConfig = SimulationConfig(),
                   seconds: int | None = None) -> dict:
    """Run the same loop as run_episode for the first `seconds` seconds (whole episode if None)."""
    seconds = scenario.duration if seconds is None else seconds
    if not 1 <= seconds <= scenario.duration:
        raise ValueError(f"Aufzeichnen geht nur für 1 bis {scenario.duration} Sekunden")
    q_values = getattr(controller, "q_values", None)
    env = TrafficEnv(scenario, sim)
    obs, _ = env.reset(seed)
    world = env.intersection
    record = {"seconds": seconds, "queues": [[] for _ in range(4)], "signal": [], "departures": [],
              "action": [], "total_wait": [], "max_wait": [[], []], "guard": []}
    if callable(q_values):
        record["q"] = []
    departed = [0] * 4
    for _ in range(seconds):
        if "q" in record:
            record["q"].append([round(value, 2) for value in q_values(obs)])
        action = controller.act(obs)
        obs, *_ = env.step(action)
        for column, queue in zip(record["queues"], world.queues):
            column.append(queue)
        record["signal"].append(signal_code(world))
        record["departures"].append(sum(1 << i for i in range(4) if world.lane_departed[i] > departed[i]))
        departed = world.lane_departed[:]
        record["action"].append(action)
        record["total_wait"].append(world.total_wait)
        record["max_wait"][0].append(max(world.lane_max_wait[:2]))
        record["max_wait"][1].append(max(world.lane_max_wait[2:]))
        record["guard"].append(world.guard_interventions)
    return record


def first_seconds(record: dict, seconds: int) -> dict:
    """The first `seconds` seconds of a recording: what record_episode returns when it stops there."""
    if not 1 <= seconds <= record["seconds"]:
        raise ValueError(f"Kürzen geht nur auf 1 bis {record['seconds']} Sekunden")
    columns = ("queues", "max_wait")  # one list per lane or axis; every other entry is one list over the seconds
    return {key: seconds if key == "seconds" else
            [column[:seconds] for column in value] if key in columns else value[:seconds]
            for key, value in record.items()}
