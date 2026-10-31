"""Greedy controller around a trained Q-table, usable wherever a controller is expected."""
from smart_traffic.agents.q_learning import QLearningAgent
from smart_traffic.agents.state import encode_state
from smart_traffic.simulation.intersection import Observation


class LearnedController:
    def __init__(self, agent: QLearningAgent, min_green: int):
        self.agent, self.min_green = agent, min_green

    def act(self, observation: Observation) -> int:
        return self.agent.act(encode_state(observation, self.min_green), training=False)

    def q_values(self, observation: Observation) -> tuple[float, float]:
        return self.agent.q_values(encode_state(observation, self.min_green))
