import random
from Agents.simple_agent import SimpleAgent
from Game.rules import get_move_pieces, move_destination, to_absolute, is_safe_square, pieces_at
from Game.constants import YARD, TRACK_START, TRACK_END

class HunterAgent:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.simple_agent = SimpleAgent(seed)

    def release(self, state, moves):
        release_moves = []
        for move in moves:
            _, pieces = get_move_pieces(state, move)

            if pieces[0].position == YARD:
                release_moves.append(move)

        return release_moves

    def count_targets(self, state, position):
        if not TRACK_START <= position <= TRACK_END:
            return 0

        targets = []
        me = state.current_player()
        for step in range(position + 1, position + 7):
            square = to_absolute(me.color, step)

            if square is None or is_safe_square(square):
                continue

            pieces = pieces_at(state, square)
            for piece in pieces:
                if piece.player_id != me.player_id:
                    targets.append(piece)

        return len(targets)

    def chase(self, state, moves):
        best_count = 0
        chases = []

        for move in moves:
            position = move_destination(state, move, state.dice_roll)
            count = self.count_targets(state, position)

            if count > best_count:
                best_count = count
                chases = [move]
            elif count > 0 and count == best_count:
                chases.append(move)

        return chases

    def choose_move(self, state, moves):
        if not moves:
            return None

        capture_moves = self.simple_agent.capture_moves(state, moves)
        if capture_moves:
            return self.rng.choice(capture_moves)

        release_moves = self.release(state, moves)
        if release_moves:
            return self.rng.choice(release_moves)

        chases = self.chase(state, moves)
        if chases:
            return self.rng.choice(chases)

        return self.simple_agent.choose_move(state, moves)
