import unittest

from Game.models import Move, initial_state
from Game.rules import legal_moves
from RL.actions import ACTIONS, action_mask, action_to_move, move_to_action


class ActionTests(unittest.TestCase):
    def test_action_ids_never_change(self):
        # A trained network depends on this exact order.
        self.assertEqual(ACTIONS, [
            (0,), (1,), (2,), (3,),
            (0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3),
        ])

    def test_every_action_converts_to_a_move_and_back(self):
        for player_id in range(4):
            for action, piece_ids in enumerate(ACTIONS):
                with self.subTest(player_id=player_id, action=action):
                    move = action_to_move(player_id, action)
                    self.assertEqual(move, Move(player_id, piece_ids))
                    self.assertEqual(move_to_action(move), action)

    def test_mask_marks_only_the_legal_moves(self):
        cases = (
            ("odd roll, no pair move", [0, 5, 20, 20], 3, [1, 2, 3]),
            ("even roll, pair can move", [0, 0, 10, 10], 4, [2, 3, 9]),
            ("six releases the yard", [0, 0, 10, 30], 6, [0, 1, 2, 3]),
            ("no legal move", [0, 0, 0, 0], 3, []),
        )
        for name, red, roll, expected in cases:
            with self.subTest(name):
                state = initial_state(4)
                for piece, position in zip(state.players[0].pieces, red):
                    piece.position = position

                mask = action_mask(legal_moves(state, roll))

                self.assertEqual(mask, [action in expected for action in range(10)])


if __name__ == "__main__":
    unittest.main()
