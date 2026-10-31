"""Compact, axis-relative state for the tabular learner."""
from bisect import bisect_right

from smart_traffic.simulation.intersection import Observation

QUEUE_BIN_EDGES = (1, 3, 6, 10, 15, 25)


def queue_bin(n: int) -> int:
    return bisect_right(QUEUE_BIN_EDGES, n)


def elapsed_bin(green_elapsed: int, min_green: int) -> int:
    if green_elapsed < min_green:
        return 0
    return 1 if green_elapsed < 15 else 2 if green_elapsed < 30 else 3


def encode_state(obs: Observation, min_green: int) -> tuple[int, int, int, int]:
    """Bins the queues relative to the green axis, so both axes share one table."""
    g = 2 * obs.green_axis
    green = obs.queues[g] + obs.queues[g + 1]
    red = sum(obs.queues) - green
    return (queue_bin(green), queue_bin(red),
            elapsed_bin(obs.green_elapsed, min_green), int(obs.clearance_remaining > 0))
