import unittest
from copy import deepcopy

from Agents.simple_agent import SimpleAgent
from Game.constants import FINISHED, TRACK_START
from Game.models import initial_state
from Game.rules import legal_moves, to_absolute


def board(red, roll, green_squares=()):
    """Red to move; green_squares are absolute squares holding one Green piece each."""
    state = initial_state(4)

    for piece, position in zip(state.players[0].pieces, red):
        piece.position = position

    green = state.players[1]
    for piece, square in zip(green.pieces, green_squares):
        piece.position = next(
            position for position in range(TRACK_START, 52)
            if to_absolute(green.color, position) == square
        )

    state.dice_roll = roll
    return state


class SimpleAgentTests(unittest.TestCase):
    def choices(self, state, seeds=40):
        """Every piece selection the agent makes across seeds."""
        moves = legal_moves(state, state.dice_roll)
        return {SimpleAgent(seed).choose_move(state, moves).piece_ids for seed in range(seeds)}

    def test_no_moves_returns_none(self):
        self.assertIsNone(SimpleAgent(0).choose_move(board((0, 0, 0, 0), 3), []))

    def test_capture_beats_front_piece(self):
        self.assertEqual(self.choices(board((5, 20, 40, 0), 3, [23])), {(1,)})

    def test_takes_an_unsafe_capture(self):
        # A second Green piece just behind the capture square could recapture.
        self.assertEqual(self.choices(board((5, 20, 40, 0), 3, [23, 21])), {(1,)})

    def test_several_captures_are_tied(self):
        self.assertEqual(self.choices(board((5, 20, 40, 0), 3, [23, 43])), {(1,), (2,)})

    def test_moves_front_piece_without_a_capture(self):
        cases = [
            ((5, 20, 40, 0), 3, {(2,)}),
            ((40, 20, 5, 0), 3, {(0,)}),                # List order does not matter.
            ((5, 20, 40, 0), 6, {(2,)}),                # Front piece beats deployment.
            ((5, 20, 53, FINISHED), 2, {(2,)}),         # Private lane counts as progress.
            ((FINISHED, 20, 56, 0), 3, {(1,)}),         # Only pieces that can move count.
        ]
        for red, roll, expected in cases:
            with self.subTest(red=red, roll=roll):
                self.assertEqual(self.choices(board(red, roll)), expected)

    def test_equal_positions_are_tied(self):
        cases = [
            ((5, 30, 30, 0), 3, {(1,), (2,)}),
            ((5, 30, 30, 0), 4, {(1,), (2,), (1, 2)}),
            ((0, 0, 0, 0), 6, {(0,), (1,), (2,), (3,)}),
        ]
        for red, roll, expected in cases:
            with self.subTest(red=red, roll=roll):
                self.assertEqual(self.choices(board(red, roll)), expected)

    def test_same_seed_repeats_and_state_is_unchanged(self):
        state = board((0, 0, 0, 0), 6)
        before = deepcopy(state)
        moves = legal_moves(state, 6)

        first, second = SimpleAgent(3), SimpleAgent(3)
        self.assertEqual(
            [first.choose_move(state, moves) for _ in range(20)],
            [second.choose_move(state, moves) for _ in range(20)],
        )
        self.assertEqual(state, before)


if __name__ == "__main__":
    unittest.main()
