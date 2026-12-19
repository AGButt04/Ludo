import unittest
from copy import deepcopy

from Agents.helpers import front_moves, release_moves
from Game.models import initial_state
from Game.rules import legal_moves


class AgentHelperTests(unittest.TestCase):
    def check(self, helper, cases):
        for name, red, roll, expected in cases:
            with self.subTest(name):
                state = initial_state(4)
                for piece, position in zip(state.players[0].pieces, red):
                    piece.position = position
                state.dice_roll = roll
                moves = legal_moves(state, roll)
                before = deepcopy((state, moves))

                result = helper(state, moves)

                self.assertEqual([move.piece_ids for move in result], expected)
                self.assertEqual((state, moves), before)

    def test_release_moves(self):
        self.check(release_moves, [
            ('two in yard', (10, 30, 0, 0), 6, [(2,), (3,)]),
            ('not a six', (10, 30, 0, 0), 3, []),
            ('nobody in yard', (5, 10, 20, 30), 6, []),
            ('start square full', (1, 1, 0, 0), 6, []),
        ])

    def test_front_moves(self):
        self.check(front_moves, [
            ('front piece', (10, 30, 0, 0), 3, [(1,)]),
            ('order does not matter', (30, 10, 0, 0), 3, [(0,)]),
            ('front piece cannot move', (55, 10, 0, 0), 3, [(1,)]),
            ('tied pair keeps singles and pair', (30, 30, 0, 0), 2, [(0,), (1,), (0, 1)]),
            ('only yard pieces', (0, 0, 0, 0), 6, [(0,), (1,), (2,), (3,)]),
            ('no moves', (0, 0, 0, 0), 3, []),
        ])


if __name__ == "__main__":
    unittest.main()
