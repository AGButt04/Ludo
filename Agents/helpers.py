"""Move rules shared by the heuristic agents."""
from Game.constants import YARD
from Game.rules import get_move_pieces


# The moves that bring a piece out of the yard.
def release_moves(state, moves):
    releases = []

    for move in moves:
        _, pieces = get_move_pieces(state, move)

        if pieces[0].position == YARD:
            releases.append(move)

    return releases


# The moves of the most advanced movable piece, keeping ties.
def front_moves(state, moves):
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
