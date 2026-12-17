import random
from Game.rules import to_absolute, is_safe_square, get_move_pieces, move_destination
from Game.constants import TRACK_START, TRACK_END
from Agents.simple_agent import SimpleAgent

# Adapted from the mixed strategy of Alvi & Ahmed (2011). The paper defends before capturing;
# here: capture, else save a piece in danger, else move the front piece.
class MixedAgent:
    def __init__(self, seed: int):
        self.rng = random.Random(seed)
        self.simple_friend = SimpleAgent(seed)

    def in_danger(self, state, piece, position):
        if not (TRACK_START <= position <= TRACK_END):
            return False

        me = state.current_player()
        abs_position = to_absolute(me.color, position)
        if is_safe_square(abs_position):
            return False

        for pie in me.pieces:
            if pie.piece_id == piece.piece_id:
                continue

            if to_absolute(me.color, pie.position) == abs_position:
                return False

        for player in state.players:
            if player.player_id == me.player_id:
                continue

            for p in player.pieces:
                opp_abs_position = to_absolute(player.color, p.position)

                if opp_abs_position is None:
                    continue

                if 1 <= (abs_position - opp_abs_position) % 52 <= 6:
                    return True

        return False

    def defensive_moves(self, state, moves):
        best_position = -1
        best_moves = []

        for move in moves:
            _, pieces = get_move_pieces(state, move)
            piece = pieces[0]  # A pair is never in danger, so one piece is enough.
            destination = move_destination(state, move, state.dice_roll)

            if not self.in_danger(state, piece, piece.position):
                continue
            if self.in_danger(state, piece, destination):
                continue

            # This move saves its piece. Keep it only if the piece is the most advanced so far.
            if piece.position > best_position:
                best_position = piece.position
                best_moves = [move]
            elif piece.position == best_position:
                best_moves.append(move)

        return best_moves

    def choose_move(self, state, moves):
        if not moves:
            return None

        capture_moves = self.simple_friend.capture_moves(state, moves)
        if capture_moves:
            return self.rng.choice(capture_moves)

        defensive_moves = self.defensive_moves(state, moves)
        if defensive_moves:
            return self.rng.choice(defensive_moves)

        return self.simple_friend.choose_move(state, moves)
