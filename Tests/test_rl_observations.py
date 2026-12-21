import unittest
from copy import deepcopy

from Game.models import initial_state
from RL.observations import observation


def check_board(dice_roll=6, remaining_rolls=(6, 3)):
    # Red 1-4, Green 11-14, Yellow 21-24, Blue 31-34.
    state = initial_state(4)
    for player, base in zip(state.players, (0, 10, 20, 30)):
        for piece, step in zip(player.pieces, range(1, 5)):
            piece.position = base + step
    state.dice_roll = dice_roll
    state.remaining_rolls = list(remaining_rolls)
    return state


def unscale(values):
    return [round(value * 57) for value in values[:16]] + [round(value * 6) for value in values[16:]]


class ObservationTests(unittest.TestCase):
    def test_learner_comes_first_then_turn_order(self):
        red, green, yellow, blue = [1, 2, 3, 4], [11, 12, 13, 14], [21, 22, 23, 24], [31, 32, 33, 34]
        expected = {
            0: red + green + yellow + blue,
            1: green + yellow + blue + red,
            2: yellow + blue + red + green,
            3: blue + red + green + yellow,
        }
        for player_id, positions in expected.items():
            with self.subTest(player_id=player_id):
                state = check_board()
                before = deepcopy(state)

                values = observation(state, player_id)

                self.assertEqual(len(values), 19)
                self.assertEqual(unscale(values), positions + [6, 6, 3])
                self.assertTrue(all(0 <= value <= 1 for value in values))
                self.assertEqual(state, before)

    def test_missing_rolls_are_zero(self):
        cases = (
            ("one waiting roll", 6, [3], [6, 3, 0]),
            ("no waiting rolls", 4, [], [4, 0, 0]),
            ("no roll at all", None, [], [0, 0, 0]),
        )
        for name, dice_roll, remaining_rolls, expected in cases:
            with self.subTest(name):
                state = check_board(dice_roll, remaining_rolls)
                before = deepcopy(state)

                values = observation(state, 1)

                self.assertEqual(len(values), 19)
                self.assertEqual(unscale(values)[16:], expected)
                self.assertEqual(state, before)

    def test_view_does_not_depend_on_whose_turn_it_is(self):
        state = check_board()
        state.current_player_index = 2

        self.assertEqual(unscale(observation(state, 0))[:4], [1, 2, 3, 4])

    def test_finished_pieces_scale_to_one(self):
        state = initial_state(4)
        for player in state.players:
            for piece in player.pieces:
                piece.position = 57

        self.assertEqual(observation(state, 2)[:16], [1.0] * 16)


if __name__ == "__main__":
    unittest.main()
