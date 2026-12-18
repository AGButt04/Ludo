import unittest
from copy import deepcopy

from Agents.hunter_agent import HunterAgent
from Game.models import initial_state
from Game.rules import legal_moves, to_absolute
from run_game import make_agent, run_game


def board(red, others=None, roll=3):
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


class HunterAgentTests(unittest.TestCase):
    def check_helper(self, name, state, expected):
        moves = legal_moves(state, state.dice_roll)
        before = deepcopy((state, moves))
        result = getattr(HunterAgent(0), name)(state, moves)
        self.assertEqual([move.piece_ids for move in result], expected)
        self.assertEqual((state, moves), before)

    def test_release(self):
        cases = [
            ('two in yard', (10, 30, 0, 0), 6, [(2,), (3,)]),
            ('not a six', (10, 30, 0, 0), 3, []),
            ('nobody in yard', (5, 10, 20, 30), 6, []),
            ('start square full', (1, 1, 0, 0), 6, []),
        ]
        for name, red, roll, expected in cases:
            with self.subTest(name):
                self.check_helper('release', board(red, roll=roll), expected)

    def test_count_targets(self):
        cases = [
            ('four ahead', {1: [17]}, 13, 1),
            ('two squares', {1: [17, 18]}, 13, 2),
            ('two on one square', {1: [17, 17]}, 13, 2),
            ('six ahead', {1: [19]}, 13, 1),
            ('seven ahead', {1: [20]}, 13, 0),
            ('same square', {1: [16]}, 16, 0),
            ('behind', {1: [18]}, 20, 0),
            ('safe square', {1: [14]}, 13, 0),
            ('Red turns home first', {2: [2]}, 48, 0),
            ('last shared square', {2: [51]}, 48, 1),
            ('home lane', {1: [17]}, 53, 0),
        ]
        for name, others, position, expected in cases:
            with self.subTest(name):
                state = board((10, 11, 0, 0), others)
                self.assertEqual(HunterAgent(0).count_targets(state, position), expected)

    def test_count_targets_uses_the_current_players_route(self):
        state = board((24, 0, 0, 0))
        state.current_player_index = 1  # Green relative 10 is square 23.
        self.assertEqual(HunterAgent(0).count_targets(state, 10), 1)

    def test_chase(self):
        cases = [
            ('one target', (10, 30, 0, 0), {1: [17]}, [(0,)]),
            ('two targets beat one', (10, 30, 0, 0), {1: [17, 36], 2: [37]}, [(1,)]),
            ('order does not matter', (30, 10, 0, 0), {1: [17, 36], 2: [37]}, [(0,)]),
            ('ties are kept', (10, 30, 0, 0), {1: [17, 36]}, [(0,), (1,)]),
            ('landing in the home lane', (50, 10, 0, 0), {1: [17]}, [(1,)]),
            ('no targets', (10, 30, 0, 0), {}, []),
        ]
        for name, red, others, expected in cases:
            with self.subTest(name):
                self.check_helper('chase', board(red, others), expected)

    def test_priority_order(self):
        cases = [
            ('capture before chase', (10, 30, 0, 0), {2: [13, 36]}, 3, {(0,)}),
            ('capture before release', (10, 30, 0, 0), {1: [16]}, 6, {(0,)}),
            ('release before chase', (10, 30, 0, 0), {1: [17]}, 6, {(2,), (3,)}),
            ('chase before front piece', (10, 30, 0, 0), {1: [17]}, 3, {(0,)}),
            ('front piece otherwise', (10, 30, 0, 0), {}, 3, {(1,)}),
            ('tied chases', (10, 30, 0, 0), {1: [17, 36]}, 3, {(0,), (1,)}),
        ]
        for name, red, others, roll, expected in cases:
            with self.subTest(name):
                state = board(red, others, roll)
                moves = legal_moves(state, roll)
                chosen = {HunterAgent(seed).choose_move(state, moves).piece_ids for seed in range(40)}
                self.assertEqual(chosen, expected)

    def test_no_moves_returns_none(self):
        self.assertIsNone(HunterAgent(0).choose_move(board((0, 0, 0, 0)), []))

    def test_plays_a_repeatable_game_without_rejections(self):
        self.assertIsInstance(make_agent("hunter", 0), HunterAgent)

        lineup = ["hunter", "simple", "random", "hunter"]
        first = run_game(seed=3, agent_types=lineup)
        self.assertEqual(first, run_game(seed=3, agent_types=lineup))
        self.assertEqual((first.invalid_choices, first.truncated), (0, False))


if __name__ == "__main__":
    unittest.main()
