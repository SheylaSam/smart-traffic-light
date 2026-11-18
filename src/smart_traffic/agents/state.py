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


# Experiment 2: the red axis' longest wait in four classes (0–14, 15–29, 30–44, 45+ s).
WAIT_BIN_EDGES = (15, 30, 45)


def wait_bin(seconds: int) -> int:
    return bisect_right(WAIT_BIN_EDGES, seconds)


def encode_state_wait(obs: Observation, min_green: int) -> tuple[int, int, int, int, int]:
    """Lauf-1 state plus the longest wait on the red axis, binned."""
    r = 2 * (1 - obs.green_axis)
    return encode_state(obs, min_green) + (wait_bin(max(obs.oldest_wait[r], obs.oldest_wait[r + 1])),)
