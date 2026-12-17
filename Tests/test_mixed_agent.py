import unittest
from copy import deepcopy

from Agents.mixed_agent import MixedAgent
from Game.models import initial_state
from Game.rules import legal_moves, to_absolute
from run_game import make_agent, run_game


def board(red, others=None, roll=2):
    """Red to move; others maps player ID to absolute squares of that player's pieces."""
    state = initial_state(4)

    for piece, position in zip(state.players[0].pieces, red):
        piece.position = position

    for player_id, squares in (others or {}).items():
        player = state.players[player_id]
        for piece, square in zip(player.pieces, squares):
            piece.position = next(
                position for position in range(1, 52)
                if to_absolute(player.color, position) == square
            )

    state.dice_roll = roll
    return state


class InDangerTests(unittest.TestCase):
    def check(self, state, position, expected, player=0, piece=0):
        state.current_player_index = player
        before = deepcopy(state)
        result = MixedAgent(0).in_danger(state, state.players[player].pieces[piece], position)
        self.assertIs(result, expected)
        self.assertEqual(state, before)

    def test_distance_and_protected_squares(self):
        # Green on 18: 1-6 squares ahead of it is dangerous, except safe square 22.
        cases = [(19, True), (20, True), (22, False), (24, True), (25, False),
                 (18, False), (17, False), (0, False), (53, False), (57, False)]
        for position, expected in cases:
            with self.subTest(position=position):
                self.check(board((20, 0, 0, 0), {1: [18]}), position, expected)

    def test_friend_on_the_square_protects(self):
        self.check(board((20, 20, 0, 0), {1: [18]}), 20, False)
        self.check(board((15, 20, 0, 0), {1: [18]}), 20, False)
        self.check(board((20, 39, 0, 0), {1: [18]}), 20, True)

    def test_every_enemy_is_checked(self):
        self.check(board((20, 0, 0, 0), {1: [30], 2: [33], 3: [18]}), 20, True)
        self.check(board((20, 0, 0, 0), {1: [30, 31, 32, 18]}), 20, True)
        self.check(board((20, 0, 0, 0)), 20, False)

    def test_wraparound_home_enemies_and_other_seats(self):
        self.check(board((3, 0, 0, 0), {3: [50]}), 3, True)

        state = board((20, 0, 0, 0), {1: [18]})
        state.players[2].pieces[0].position = 54
        state.players[3].pieces[0].position = 57
        self.check(state, 20, True)

        state = board((18, 0, 0, 0), {1: [20]})
        self.check(state, state.players[1].pieces[0].position, True, player=1)


class MixedAgentTests(unittest.TestCase):
    def test_defensive_moves(self):
        cases = [
            ('one savable', (20, 39, 0, 0), [18], 2, [(0,)]),
            ('most advanced savable', (20, 33, 0, 0), [18, 31], 2, [(1,)]),
            ('list order does not matter', (33, 20, 0, 0), [18, 31], 2, [(0,)]),
            ('advanced piece cannot be saved', (20, 30, 0, 0), [18, 28], 2, [(0,)]),
            ('nothing in danger', (20, 39, 0, 0), [], 2, []),
            ('no move saves it', (20, 39, 0, 0), [18], 3, []),
            ('joining a friend saves it', (20, 23, 0, 0), [16], 3, [(0,)]),
            ('pair is not in danger', (20, 20, 0, 0), [18], 4, []),
            ('home lane saves it', (50, 0, 0, 0), [48], 3, [(0,)]),
        ]
        for name, red, green, roll, expected in cases:
            with self.subTest(name):
                state = board(red, {1: green}, roll)
                before = deepcopy(state)
                result = MixedAgent(0).defensive_moves(state, legal_moves(state, roll))
                self.assertEqual([move.piece_ids for move in result], expected)
                self.assertEqual(state, before)

    def test_priority_order(self):
        cases = [
            ('capture before defence', (20, 39, 0, 0), [18, 41], 2, {(1,)}),
            ('defence before front piece', (20, 39, 0, 0), [18], 2, {(0,)}),
            ('front piece when nothing can be saved', (20, 39, 0, 0), [18], 3, {(1,)}),
            ('tied captures', (5, 20, 39, 0), [23, 42], 3, {(1,), (2,)}),
        ]
        for name, red, green, roll, expected in cases:
            with self.subTest(name):
                state = board(red, {1: green}, roll)
                moves = legal_moves(state, roll)
                chosen = {MixedAgent(seed).choose_move(state, moves).piece_ids for seed in range(40)}
                self.assertEqual(chosen, expected)

    def test_no_moves_returns_none(self):
        self.assertIsNone(MixedAgent(0).choose_move(board((0, 0, 0, 0)), []))

    def test_plays_a_repeatable_game_without_rejections(self):
        self.assertIsInstance(make_agent("mixed", 0), MixedAgent)

        lineup = ["mixed", "simple", "random", "mixed"]
        first = run_game(seed=3, agent_types=lineup)
        self.assertEqual(first, run_game(seed=3, agent_types=lineup))
        self.assertEqual((first.invalid_choices, first.truncated), (0, False))


if __name__ == "__main__":
    unittest.main()
