import unittest
from copy import deepcopy

from Agents.guardian_agent import GuardianAgent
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


class GuardianAgentTests(unittest.TestCase):
    def check_helper(self, name, state, expected):
        moves = legal_moves(state, state.dice_roll)
        before = deepcopy((state, moves))
        result = getattr(GuardianAgent(0), name)(state, moves)
        self.assertEqual([move.piece_ids for move in result], expected)
        self.assertEqual((state, moves), before)

    def check_danger(self, state, position, expected, player=0):
        state.current_player_index = player
        before = deepcopy(state)
        result = GuardianAgent(0).in_danger(state, state.players[player].pieces[0], position)
        self.assertIs(result, expected)
        self.assertEqual(state, before)

    def test_in_danger_distance_and_protected_squares(self):
        # Green on 18: 1-6 squares ahead of it is dangerous, except safe square 22.
        cases = [(19, True), (20, True), (22, False), (24, True), (25, False),
                 (18, False), (17, False), (0, False), (53, False), (57, False)]
        for position, expected in cases:
            with self.subTest(position=position):
                self.check_danger(board((20, 0, 0, 0), {1: [18]}), position, expected)

    def test_in_danger_friends_enemies_and_wraparound(self):
        self.check_danger(board((20, 20, 0, 0), {1: [18]}), 20, False)
        self.check_danger(board((15, 20, 0, 0), {1: [18]}), 20, False)
        self.check_danger(board((20, 39, 0, 0), {1: [18]}), 20, True)
        self.check_danger(board((20, 0, 0, 0), {1: [30], 2: [33], 3: [18]}), 20, True)
        self.check_danger(board((20, 0, 0, 0), {1: [30, 31, 32, 18]}), 20, True)
        self.check_danger(board((3, 0, 0, 0), {3: [50]}), 3, True)

        state = board((18, 0, 0, 0), {1: [20]})
        self.check_danger(state, state.players[1].pieces[0].position, True, player=1)

    def test_defensive_moves(self):
        cases = [
            ('one savable', (20, 39, 0, 0), [18], 2, [(0,)]),
            ('most advanced savable', (20, 33, 0, 0), [18, 31], 2, [(1,)]),
            ('advanced piece cannot be saved', (20, 30, 0, 0), [18, 28], 2, [(0,)]),
            ('nothing in danger', (20, 39, 0, 0), [], 2, []),
            ('no move saves it', (20, 39, 0, 0), [18], 3, []),
            ('joining a friend saves it', (20, 23, 0, 0), [16], 3, [(0,)]),
            ('pair is not in danger', (20, 20, 0, 0), [18], 4, []),
            ('home lane saves it', (50, 0, 0, 0), [48], 3, [(0,)]),
        ]
        for name, red, green, roll, expected in cases:
            with self.subTest(name):
                self.check_helper('defensive_moves', board(red, {1: green}, roll), expected)

    def test_shelter(self):
        cases = [
            ('safe square', (20, 30, 0, 0), 2, [(0,)]),
            ('enters the home lane', (50, 20, 0, 0), 3, [(0,)]),
            ('straight to the finish', (51, 10, 0, 0), 6, [(0,)]),
            ('joins a friend', (27, 30, 0, 0), 3, [(0,)]),
            ('already in the home lane', (53, 20, 0, 0), 2, [(1,)]),
            ('most advanced of two', (10, 12, 0, 0), 2, [(1,)]),
            ('pair onto a safe square', (20, 20, 0, 0), 4, [(0, 1)]),
            ('last shared square is not shelter', (48, 10, 0, 0), 3, []),
            ('release is not shelter', (0, 30, 0, 0), 6, []),
            ('none in reach', (10, 30, 0, 0), 3, []),
        ]
        for name, red, roll, expected in cases:
            with self.subTest(name):
                self.check_helper('shelter', board(red, roll=roll), expected)

    def test_priority_order(self):
        cases = [
            ('save before capture', (20, 39, 0, 0), {1: [18, 41]}, 2, {(0,)}),
            ('save before release', (20, 39, 0, 0), {1: [15]}, 6, {(0,)}),
            ('release before shelter', (21, 30, 0, 0), {}, 6, {(2,), (3,)}),
            ('shelter before front piece', (20, 30, 0, 0), {}, 2, {(0,)}),
            ('front piece otherwise', (10, 30, 0, 0), {}, 3, {(1,)}),
        ]
        for name, red, others, roll, expected in cases:
            with self.subTest(name):
                state = board(red, others, roll)
                moves = legal_moves(state, roll)
                chosen = {GuardianAgent(seed).choose_move(state, moves).piece_ids for seed in range(40)}
                self.assertEqual(chosen, expected)

    def test_no_moves_returns_none(self):
        self.assertIsNone(GuardianAgent(0).choose_move(board((0, 0, 0, 0)), []))

    def test_plays_a_repeatable_game_without_rejections(self):
        self.assertIsInstance(make_agent("guardian", 0), GuardianAgent)

        lineup = ["guardian", "simple", "hunter", "guardian"]
        first = run_game(seed=3, agent_types=lineup)
        self.assertEqual(first, run_game(seed=3, agent_types=lineup))
        self.assertEqual((first.invalid_choices, first.truncated), (0, False))


if __name__ == "__main__":
    unittest.main()
