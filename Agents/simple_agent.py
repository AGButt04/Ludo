import random
from Agents.AGB import PersonalAgent
from Game.rules import get_move_pieces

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

        most_advanced = -1
        advanced_moves = []
        for move in moves:
            player, pieces = get_move_pieces(state, move)

            if pieces[0].position > most_advanced:
                most_advanced = pieces[0].position

        for move in moves:
            player, pieces = get_move_pieces(state, move)

            if pieces[0].position == most_advanced:
                advanced_moves.append(move)

        return self.rng.choice(advanced_moves)


