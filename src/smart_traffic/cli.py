"""Run the initial fixed-time baseline."""
import argparse
import json
from smart_traffic.agents.fixed_time import FixedTimeAgent
from smart_traffic.simulation.intersection import Intersection


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=300)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if args.steps < 1:
        parser.error("--steps must be positive")
    env = Intersection(seed=args.seed)
    agent = FixedTimeAgent()
    for _ in range(args.steps):
        env.step(agent.act(env.observe()))
    print(json.dumps({"controller": "fixed_time", "steps": args.steps,
                      "seed": args.seed, "arrived": env.arrived,
                      "departed": env.departed, "remaining_queues": env.queues,
                      "total_wait_vehicle_seconds": env.total_wait,
                      "mean_departed_wait_seconds": env.snapshot()["mean_departed_wait"],
                      "max_wait_seconds": env.max_wait}, indent=2))


if __name__ == "__main__":
    main()
