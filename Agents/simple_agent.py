import random
from Agents.AGB import PersonalAgent
from Agents.helpers import front_moves

class SimpleAgent:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        personal_agent = PersonalAgent(seed)
        self.capture_moves = personal_agent.capture_moves

    def choose_move(self, state, moves):
        if not moves:
            return None

        capture_moves = self.capture_moves(state, moves)
        if capture_moves:
            return self.rng.choice(capture_moves)

        return self.rng.choice(front_moves(state, moves))
