"""Disjoint seed ranges: training episodes, tuning (validation), final test and training runs."""
VALIDATION_SEEDS = tuple(range(1000, 1020))
TEST_SEEDS = tuple(range(2000, 2050))
TRAINING_RUN_SEEDS = (1, 2, 3, 4, 5)
EPISODE_SEED_RANGE = (1_000_000, 2_000_000)  # half-open; training episode seeds are drawn from here
