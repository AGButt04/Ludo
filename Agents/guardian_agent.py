import random
from Game.rules import to_absolute, is_safe_square, get_move_pieces, move_destination
from Game.constants import YARD, TRACK_START, TRACK_END


class GuardianAgent:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)

    def in_danger(self, state, piece, position):
        if not (TRACK_START <= position <= TRACK_END):
            return False

        me = state.current_player()
        abs_position = to_absolute(me.color, position)
        if is_safe_square(abs_position):
            return False

        for friend in me.pieces:
            if friend.piece_id == piece.piece_id:
                continue

            if to_absolute(me.color, friend.position) == abs_position:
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

    def release(self, state, moves):
        release_moves = []

        for move in moves:
            _, pieces = get_move_pieces(state, move)

            if pieces[0].position == YARD:
                release_moves.append(move)

        return release_moves

    # The moves of the most advanced piece, keeping ties.
    def front_moves(self, state, moves):
        best_position = -1
        best_moves = []

        for move in moves:
            _, pieces = get_move_pieces(state, move)

            if pieces[0].position > best_position:
                best_position = pieces[0].position
                best_moves = [move]
            elif pieces[0].position == best_position:
                best_moves.append(move)

        return best_moves

    def shelter(self, state, moves):
        shelter_moves = []
        me = state.current_player()

        for move in moves:
            _, pieces = get_move_pieces(state, move)

            # Yard pieces belong to release; home-lane pieces are already safe.
            if not TRACK_START <= pieces[0].position <= TRACK_END:
                continue

            lands = move_destination(state, move, state.dice_roll)

            if lands > TRACK_END:
                shelter_moves.append(move)
            elif is_safe_square(to_absolute(me.color, lands)):
                shelter_moves.append(move)
            elif any(friend.position == lands for friend in me.pieces):
                shelter_moves.append(move)

        return self.front_moves(state, shelter_moves)

    def choose_move(self, state, moves):
        if not moves:
            return None

        saves = self.defensive_moves(state, moves)
        if saves:
            return self.rng.choice(saves)

        releases = self.release(state, moves)
        if releases:
            return self.rng.choice(releases)

        shelters = self.shelter(state, moves)
        if shelters:
            return self.rng.choice(shelters)

        return self.rng.choice(self.front_moves(state, moves))
