import unittest
from copy import deepcopy

from Game.models import initial_state
from RL.rewards import reward


def board(red=(0, 0, 0, 0), blue=(0, 0, 0, 0)):
    state = initial_state(4)
    for piece, position in zip(state.players[0].pieces, red):
        piece.position = position
    for piece, position in zip(state.players[3].pieces, blue):
        piece.position = position
    return state


class RewardTests(unittest.TestCase):
    def test_sparse_rewards_for_every_player(self):
        cases = (
            ("nobody has won", board(), [0, 0, 0, 0]),
            ("one piece short of winning", board(red=(57, 57, 57, 56)), [0, 0, 0, 0]),
            ("Red won", board(red=(57, 57, 57, 57)), [1, -1, -1, -1]),
            ("Blue won", board(blue=(57, 57, 57, 57)), [-1, -1, -1, 1]),
        )
        for name, state, expected in cases:
            with self.subTest(name):
                before = deepcopy(state)

                rewards = [reward(state, player_id) for player_id in range(4)]

                self.assertEqual(rewards, expected)
                self.assertEqual(state, before)


if __name__ == "__main__":
    unittest.main()
