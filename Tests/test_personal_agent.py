"""Personal-agent helpers: recognize wins and threats without changing the board."""
import unittest
from copy import deepcopy

from Agents.AGB import PersonalAgent
from Game.models import initial_state, Move
from Game.rules import legal_moves
from run_game import make_agent


class PersonalAgentChecks(unittest.TestCase):
    def test_safe_moves_include_non_captures(self):
        state = initial_state(4)
        state.dice_roll = 2
        state.players[0].pieces[0].position = 14
        state.players[0].pieces[1].position = 53
        state.players[2].pieces[0].position = 40  # Can capture Red at 16.
        moves = legal_moves(state, 2)
        before, original_moves = deepcopy(state), deepcopy(moves)
        agent = PersonalAgent()
        self.assertEqual(agent.safe_moves(state, moves), [Move(0, (1,))])
        self.assertEqual(agent.safe_capture_moves(state, moves), [])
        self.assertEqual(agent.safe_moves(state, []), [])
        self.assertEqual(state, before)
        self.assertEqual(moves, original_moves)
        state = initial_state(4)
        state.dice_roll = 6
        moves = legal_moves(state, 6)
        self.assertEqual(agent.safe_moves(state, moves), moves)

    def test_exposed_safe_square_moves(self):
        cases = (
            ("exposed single", 0, [(0, 0, 14), (2, 0, 40)], 2, (0,), True),
            ("safe departure", 0, [(0, 0, 14)], 2, (0,), False),
            ("exposed pair once", 0, [(0, 0, 14), (0, 1, 14), (2, 0, 40), (2, 1, 40)], 4, (0, 1), True),
            ("different color mapping", 1, [(1, 0, 1), (0, 0, 14)], 2, (0,), True),
            ("already unsafe origin", 0, [(0, 0, 15), (2, 0, 40)], 2, (0,), False),
            ("enter home", 0, [(0, 0, 48), (1, 0, 35)], 4, (0,), False),
            ("yard release", 0, [], 6, (0,), False),
            ("private lane", 0, [(0, 0, 53)], 2, (0,), False),
        )
        for label, owner, placements, roll, selected, flagged in cases:
            with self.subTest(case=label):
                state = initial_state(4)
                state.current_player_index = owner
                state.dice_roll = roll
                for player_id, piece_id, position in placements:
                    state.players[player_id].pieces[piece_id].position = position
                move = Move(owner, selected)
                self.assertIn(move, legal_moves(state, roll))
                moves = [move]
                before, original_moves = deepcopy(state), deepcopy(moves)
                agent = PersonalAgent()
                self.assertEqual(agent.exposed_safe_square_moves(state, moves), [move] if flagged else [])
                self.assertEqual(agent.exposed_safe_square_moves(state, []), [])
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)

    def test_capture_or_home_entry(self):
        cases = (
            ("low progress capture beats safe entry", [(0, 0, 50), (0, 1, 13), (1, 0, 3)], [(1,)]),
            ("rank captures before entry", [(0, 0, 50), (0, 1, 13), (0, 2, 21), (1, 0, 3), (2, 0, 50)], [(2,)]),
            ("rescue threatened home entrant", [(0, 0, 50), (0, 1, 13), (1, 0, 3), (3, 0, 10)], [(0,)]),
            ("unsafe capture yields to entry", [(0, 0, 50), (0, 1, 13), (1, 0, 3), (2, 0, 40)], [(0,)]),
            ("entry without capture", [(0, 0, 50)], [(0,)]),
            ("capture without entry", [(0, 0, 13), (1, 0, 3)], [(0,)]),
            ("neither", [], []),
        )
        for label, placements, expected in cases:
            with self.subTest(case=label):
                state = initial_state(4)
                state.dice_roll = 3
                for owner, piece, position in placements:
                    state.players[owner].pieces[piece].position = position
                moves = legal_moves(state, 3)
                before, original_moves = deepcopy(state), deepcopy(moves)
                actual = PersonalAgent().capture_or_home_entry(state, moves)
                self.assertEqual([move.piece_ids for move in actual], expected)
                self.assertEqual(PersonalAgent().capture_or_home_entry(state, []), [])
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)

    def test_choose_move_follows_priorities(self):
        # Same positions as test_capture_or_deployment: the priority list, not chance, decides.
        cases = (
            ("capture past halfway", [(0, 0, 10), (2, 0, 42)], {(0,)}),
            ("deploy over small capture", [(0, 0, 10), (1, 0, 3)], {(1,), (2,), (3,)}),
            # Red 30 is threatened by Blue at absolute 26; saving it beats capturing Yellow 42.
            ("rescue advanced piece over capture", [(0, 0, 10), (2, 0, 42), (0, 1, 30), (3, 0, 39)], {(1,)}),
            ("rescue threatened home entrant over capture", [(0, 0, 10), (2, 0, 42), (0, 1, 47), (1, 0, 30)], {(1,)}),
        )
        for label, placements, allowed in cases:
            for seed in range(5):
                with self.subTest(case=label, seed=seed):
                    state = initial_state(4)
                    state.dice_roll = 6
                    for owner, piece, position in placements:
                        state.players[owner].pieces[piece].position = position
                    moves = legal_moves(state, 6)
                    before, original_moves = deepcopy(state), deepcopy(moves)
                    move = PersonalAgent(seed).choose_move(state, moves)
                    self.assertIn(move.piece_ids, allowed)
                    self.assertEqual(state, before)
                    self.assertEqual(moves, original_moves)

    def test_choose_move_seeded_and_never_passes(self):
        state = initial_state(4)
        state.dice_roll = 6
        moves = legal_moves(state, 6)
        self.assertIsNone(PersonalAgent(0).choose_move(state, []))
        for seed in range(5):
            with self.subTest(seed=seed):
                first = PersonalAgent(seed).choose_move(state, moves)
                again = PersonalAgent(seed).choose_move(state, moves)
                self.assertIn(first, moves)
                self.assertEqual(first, again)

    def test_capture_or_deployment(self):
        # Red piece 0 at relative 10 can roll 6 onto absolute 16.
        # Yellow 42, Green 3 and Blue 39 sit at absolute 16, 16 and 26.
        cases = (
            ("capture past halfway beats deployment", 6, [(0, 0, 10), (2, 0, 42)], [(0,)]),
            ("deployment beats capture below halfway", 6, [(0, 0, 10), (1, 0, 3)], [(1,), (2,), (3,)]),
            ("no capture: leave it to later steps", 6, [(0, 0, 10)], []),
            # Advanced rescue now happens earlier, in advanced_protection (see choose_move test).
            ("advanced rescue is not this helper's job", 6, [(0, 0, 10), (2, 0, 42), (0, 1, 30), (3, 0, 39)], [(0,)]),
            # Red 47 is threatened by Green at absolute 43 and can enter home with the 6.
            ("threatened home entrant: leave it to step 4", 6, [(0, 0, 10), (2, 0, 42), (0, 1, 47), (1, 0, 30)], []),
            ("no deployment: leave it to later steps", 3, [(0, 0, 13), (2, 0, 42)], []),
        )
        for label, roll, placements, expected in cases:
            with self.subTest(case=label):
                state = initial_state(4)
                state.dice_roll = roll
                for owner, piece, position in placements:
                    state.players[owner].pieces[piece].position = position
                moves = legal_moves(state, roll)
                before, original_moves = deepcopy(state), deepcopy(moves)
                actual = PersonalAgent().capture_or_deployment(state, moves)
                self.assertEqual([move.piece_ids for move in actual], expected)
                self.assertEqual(PersonalAgent().capture_or_deployment(state, []), [])
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)

    def test_home_entry_moves(self):
        for positions, roll, expected in (
            ([50, 0, 0, 0], 3, [(0,)]),
            ([51, 0, 0, 0], 1, [(0,)]),
            ([51, 0, 0, 0], 6, [(0,)]),
            ([50, 50, 0, 0], 4, [(0,), (1,), (0, 1)]),
            ([53, 0, 0, 0], 2, []),
            ([48, 0, 0, 0], 3, []),
            ([0, 0, 0, 0], 6, []),
        ):
            with self.subTest(positions=positions, roll=roll):
                state = initial_state(4)
                state.current_player_index = 2
                state.dice_roll = roll
                for piece, position in zip(state.current_player().pieces, positions):
                    piece.position = position
                moves = legal_moves(state, roll)
                before, original_moves = deepcopy(state), deepcopy(moves)
                actual = PersonalAgent().home_entry_moves(state, moves)
                self.assertEqual([move.piece_ids for move in actual], expected)
                self.assertEqual(PersonalAgent().home_entry_moves(state, []), [])
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)

    def test_capture_progress_ranking(self):
        cases = (
            ("advanced single", [(0, 0, 12), (0, 1, 20), (1, 0, 3), (2, 0, 50)], 4, [(1,)]),
            ("unsafe advanced single", [(0, 0, 12), (0, 1, 20), (1, 0, 3), (2, 0, 50), (3, 0, 35)], 4, [(0,)]),
            ("equal captures retain both choices", [(0, 0, 12), (0, 1, 12), (1, 0, 3)], 4, [(0,), (1,)]),
            ("advanced pair once", [(0, 0, 14), (0, 1, 14), (0, 2, 30), (0, 3, 30), (1, 0, 3), (1, 1, 3), (2, 0, 6), (2, 1, 6)], 4, [(2, 3)]),
        )
        for label, placements, roll, expected in cases:
            with self.subTest(case=label):
                state = initial_state(4)
                state.dice_roll = roll
                for owner, piece, position in placements:
                    state.players[owner].pieces[piece].position = position
                moves = legal_moves(state, roll)
                before, original_moves = deepcopy(state), deepcopy(moves)
                actual = PersonalAgent().preferred_capture_moves(state, moves)
                self.assertEqual([move.piece_ids for move in actual], expected)
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)

    def test_preferred_capture_moves(self):
        for exposed_pair in (False, True):
            with self.subTest(exposed_pair=exposed_pair):
                state = initial_state(4)
                state.dice_roll = 4
                for piece_id in (0, 1):
                    state.players[0].pieces[piece_id].position = 14
                    state.players[1].pieces[piece_id].position = 3
                    if exposed_pair:
                        # Blue pair at shared 14 can recapture Red's pair at 16.
                        state.players[3].pieces[piece_id].position = 27
                state.players[0].pieces[2].position = 20
                state.players[2].pieces[0].position = 50  # Shared square 24.
                pair, single = Move(0, (0, 1)), Move(0, (2,))
                moves = legal_moves(state, 4)
                self.assertIn(pair, moves)
                self.assertIn(single, moves)
                before, original_moves = deepcopy(state), deepcopy(moves)
                agent = PersonalAgent()
                self.assertEqual(agent.preferred_capture_moves(state, moves), [single] if exposed_pair else [pair])
                self.assertEqual(agent.preferred_capture_moves(state, [single]), [single])
                self.assertEqual(agent.preferred_capture_moves(state, []), [])
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)
        state = initial_state(4)
        state.dice_roll = 6
        self.assertEqual(PersonalAgent().preferred_capture_moves(state, legal_moves(state, 6)), [])

    def test_safe_capture_moves(self):
        for pair in (False, True):
            for exposed in (False, True):
                with self.subTest(pair=pair, exposed=exposed):
                    state = initial_state(4)
                    state.dice_roll = 4 if pair else 2
                    selected = (0, 1) if pair else (0,)
                    for piece_id in selected:
                        state.players[0].pieces[piece_id].position = 14
                        state.players[1].pieces[piece_id].position = 3
                        if exposed:
                            # Yellow starts on shared safe square 14 and can
                            # recapture Red on unsafe square 16 next turn.
                            state.players[2].pieces[piece_id].position = 40
                    move = Move(0, selected)
                    self.assertIn(move, legal_moves(state, state.dice_roll))
                    before = deepcopy(state)
                    actual = PersonalAgent().safe_capture_moves(state, [move])
                    self.assertEqual(actual, [] if exposed else [move])
                    self.assertEqual(state, before)
        state = initial_state(4)
        state.dice_roll = 6
        self.assertEqual(PersonalAgent().safe_capture_moves(state, legal_moves(state, 6)), [])
        self.assertEqual(PersonalAgent().safe_capture_moves(state, []), [])

    def test_win_preventing_moves(self):
        for label, green_position, blue_threat, expected in (
            ("capture prevents win", 51, False, [(0,)]),
            ("private lane cannot be captured", 56, False, []),
            ("another threat remains", 51, True, []),
            ("no emergency", 40, False, []),
        ):
            with self.subTest(case=label):
                state = initial_state(4)
                state.dice_roll = 2
                state.players[0].pieces[0].position = 10
                state.players[0].pieces[1].position = 20
                # Green relative 51 is shared square 12, capturable by Red 10->12.
                for piece, position in zip(state.players[1].pieces, [57, 57, 57, green_position]):
                    piece.position = position
                if blue_threat:
                    for piece, position in zip(state.players[3].pieces, [57, 57, 57, 56]):
                        piece.position = position
                moves = legal_moves(state, 2)
                before, original_moves = deepcopy(state), deepcopy(moves)
                agent = PersonalAgent()
                actual = agent.win_preventing_moves(state, moves)
                self.assertEqual([m.piece_ids for m in actual], expected)
                self.assertEqual(agent.win_preventing_moves(state, []), [])
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)

    def test_winning_threats_preserve_perspective_after_turn_advances(self):
        state = initial_state(4)
        state.dice_roll = 2
        state.players[0].pieces[0].position = 20
        for piece, position in zip(state.players[1].pieces, [57, 57, 57, 51]):
            piece.position = position
        agent = PersonalAgent()
        after = agent.simulate_move(state, Move(0, (0,)))
        self.assertEqual(after.current_player().player_id, 1)
        before = deepcopy(after)
        self.assertEqual(agent.immediate_winning_threats(after, player_id=0), [(1, 6)])
        self.assertEqual(after, before)

    def test_immediate_winning_threats(self):
        cases = (
            ("single", {1: [57, 57, 57, 56]}, [(1, 1)]),
            ("pair", {2: [57, 57, 55, 55]}, [(2, 4)]),
            ("multiple opponents", {1: [57, 57, 57, 51], 3: [57, 57, 54, 54]}, [(1, 6), (3, 6)]),
            ("exclude current player", {0: [57, 57, 57, 56]}, []),
            ("two separate unfinished pieces", {1: [57, 57, 55, 56]}, []),
            ("game ended", {1: [57, 57, 57, 56], 2: [57, 57, 57, 57]}, []),
        )
        for label, placements, expected in cases:
            with self.subTest(case=label):
                state = initial_state(4)
                state.dice_roll, state.remaining_rolls = 3, [2]
                for owner, positions in placements.items():
                    for piece, position in zip(state.players[owner].pieces, positions):
                        piece.position = position
                before = deepcopy(state)
                self.assertEqual(PersonalAgent().immediate_winning_threats(state), expected)
                self.assertEqual(state, before)

    def test_capture_moves(self):
        state = initial_state(4)
        state.dice_roll = 2
        state.players[0].pieces[0].position = 14
        state.players[0].pieces[1].position = 20
        state.players[1].pieces[0].position = 3
        moves = legal_moves(state, 2)
        before, original_moves = deepcopy(state), deepcopy(moves)
        agent = PersonalAgent()
        self.assertEqual(agent.capture_moves(state, moves), [Move(0, (0,))])
        self.assertEqual(agent.capture_moves(state, [Move(0, (1,))]), [])
        self.assertEqual(agent.capture_moves(state, []), [])
        self.assertEqual(state, before)
        self.assertEqual(moves, original_moves)

    def test_captured_pieces(self):
        cases = (
            ("single", [(0, 0, 14), (1, 0, 3)], 2, (0,), [(1, 0, 3)]),
            ("pair", [(0, 0, 14), (0, 1, 14), (1, 0, 3), (1, 1, 3)], 4, (0, 1), [(1, 0, 3), (1, 1, 3)]),
            ("safe square", [(0, 0, 20), (1, 0, 9)], 2, (0,), []),
            ("yard pieces are not captures", [], 6, (0,), []),
        )
        for label, placements, roll, selected, expected in cases:
            with self.subTest(case=label):
                state = initial_state(4)
                state.dice_roll = roll
                for owner, piece, position in placements:
                    state.players[owner].pieces[piece].position = position
                before = deepcopy(state)
                captured = PersonalAgent().captured_pieces(state, Move(0, selected))
                self.assertEqual([(p.player_id, p.piece_id, p.position) for p in captured], expected)
                self.assertEqual(state, before)

    def test_deployment_or_protection(self):
        cases = (
            ("below halfway", [(0, 0, 26), (1, 0, 12)], 6, [(1,), (2,), (3,)]),
            # Position 27 itself is safe, so it does not need protection.
            ("halfway boundary is safe", [(0, 0, 27), (1, 0, 12)], 6, [(1,), (2,), (3,)]),
            ("advanced savable", [(0, 0, 28), (2, 0, 1)], 6, [(0,)]),
            ("advanced unsavable", [(0, 0, 30), (2, 0, 1), (1, 0, 20)], 6, [(1,), (2,), (3,)]),
            ("no deployment protect lower", [(0, 0, 20), (1, 0, 5)], 2, [(0,)]),
            ("neither available", [], 3, []),
        )
        for label, placements, roll, expected in cases:
            with self.subTest(case=label):
                state = initial_state(4)
                state.dice_roll = roll
                for owner, piece, position in placements:
                    state.players[owner].pieces[piece].position = position
                moves = legal_moves(state, roll)
                before, original_moves = deepcopy(state), deepcopy(moves)
                actual = PersonalAgent().deployment_or_protection(state, moves)
                self.assertEqual([move.piece_ids for move in actual], expected)
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)

    def test_protection_minimum_position(self):
        state = initial_state(4)
        state.dice_roll = 6
        state.players[0].pieces[0].position = 26
        state.players[1].pieces[0].position = 12
        moves = legal_moves(state, 6)
        agent = PersonalAgent()
        self.assertEqual([m.piece_ids for m in agent.protective_moves(state, moves, 26)], [(0,)])
        self.assertEqual(agent.protective_moves(state, moves, 27), [])

    def test_deployment_moves(self):
        for positions, roll, expected in (
            ([0, 0, 10, 20], 6, [(0,), (1,)]),
            ([0, 0, 0, 0], 3, []),
            ([1, 1, 0, 0], 6, []),  # Own pair fills the starting square.
            ([10, 20, 30, 40], 6, []),
        ):
            with self.subTest(positions=positions, roll=roll):
                state = initial_state(4)
                state.current_player_index = 2
                state.dice_roll = roll
                for piece, position in zip(state.current_player().pieces, positions):
                    piece.position = position
                moves = legal_moves(state, roll)
                before, original_moves = deepcopy(state), deepcopy(moves)
                actual = PersonalAgent().deployment_moves(state, moves)
                self.assertEqual([move.piece_ids for move in actual], expected)
                self.assertEqual(PersonalAgent().deployment_moves(state, []), [])
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)

    def test_protective_moves(self):
        cases = (
            # Both can reach safe squares; protect the more advanced piece.
            ("advanced first", [(0, 0, 17), (0, 1, 30), (1, 0, 1), (2, 0, 1)], 5, [(1,)]),
            # Red 30->32 remains in Yellow's reach; Red 20->22 is safe.
            ("skip unsavable", [(0, 0, 20), (0, 1, 30), (1, 0, 5), (2, 0, 1)], 2, [(0,)]),
            ("still threatened", [(0, 0, 16), (1, 0, 1)], 1, []),
            # Capture the attacker on unsafe square 16 using another red piece.
            ("indirect protection", [(0, 0, 18), (0, 1, 14), (1, 0, 3)], 2, [(1,)]),
            ("no threats", [], 6, []),
        )
        for label, placements, roll, expected in cases:
            with self.subTest(case=label):
                state = initial_state(4)
                state.dice_roll = roll
                for owner, piece, position in placements:
                    state.players[owner].pieces[piece].position = position
                moves = legal_moves(state, roll)
                before, original_moves = deepcopy(state), deepcopy(moves)
                actual = PersonalAgent().protective_moves(state, moves)
                self.assertEqual([move.piece_ids for move in actual], expected)
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)

    def test_threatened_pieces_order_and_owner(self):
        state = initial_state(4)
        self.assertEqual(PersonalAgent().threatened_pieces(state), [])
        state.players[0].pieces[0].position = 16
        state.players[0].pieces[1].position = 30
        state.players[1].pieces[0].position = 1
        state.players[2].pieces[0].position = 1
        before = deepcopy(state)
        pieces = PersonalAgent().threatened_pieces(state)
        self.assertEqual([(p.player_id, p.piece_id) for p in pieces], [(0, 1), (0, 0)])
        self.assertEqual(state, before)
        state = initial_state(4)
        state.current_player_index = 1
        state.players[1].pieces[0].position = 3
        state.players[0].pieces[0].position = 14
        before = deepcopy(state)
        pieces = PersonalAgent().threatened_pieces(state)
        self.assertEqual([(p.player_id, p.piece_id) for p in pieces], [(1, 0)])
        self.assertEqual(state, before)

    def test_capture_threats(self):
        # Positions are relative to each owner; expected threats are hand-calculated.
        cases = (
            ("single capture", [(0, 0, 16), (1, 0, 1)], [(1, 2)]),
            ("later opponent", [(0, 0, 30), (2, 0, 1)], [(2, 3)]),
            ("split pair counted once", [(0, 0, 16), (1, 0, 1), (1, 1, 1)], [(1, 2)]),
            ("pair captures pair", [(0, 0, 16), (0, 1, 16), (1, 0, 1), (1, 1, 1)], [(1, 4)]),
            ("single cannot capture pair", [(0, 0, 16), (0, 1, 16), (1, 0, 1)], []),
            # Yellow's pair at absolute 15 blocks Green's route to Red at 16.
            ("blocked route", [(0, 0, 16), (1, 0, 1), (2, 0, 41), (2, 1, 41)], [(2, 1)]),
        )
        for label, placements, expected in cases:
            with self.subTest(case=label):
                state = initial_state(4)
                state.dice_roll, state.remaining_rolls = 6, [4]
                for owner, piece, position in placements:
                    state.players[owner].pieces[piece].position = position
                before = deepcopy(state)
                self.assertEqual(PersonalAgent().capture_threats(state, 0, 0), expected)
                self.assertEqual(state, before)

    def test_capture_threats_protected_positions_and_finished_game(self):
        for position in (0, 14, 52, 57):
            with self.subTest(position=position):
                state = initial_state(4)
                state.players[0].pieces[0].position = position
                state.players[1].pieces[0].position = 1
                before = deepcopy(state)
                self.assertEqual(PersonalAgent().capture_threats(state, 0, 0), [])
                self.assertEqual(state, before)
        state = initial_state(4)
        state.players[0].pieces[0].position = 16
        state.players[1].pieces[0].position = 1
        for piece in state.players[3].pieces:
            piece.position = 57
        before = deepcopy(state)
        self.assertEqual(PersonalAgent().capture_threats(state, 0, 0), [])
        self.assertEqual(state, before)

    def test_simulation_preserves_original_state(self):
        state = initial_state(4)
        state.dice_roll, state.remaining_rolls = 6, [4]
        before = deepcopy(state)
        simulated = PersonalAgent().simulate_move(state, Move(0, (0,)))
        self.assertEqual(state, before)
        self.assertIsNot(simulated, state)
        self.assertEqual(simulated.players[0].pieces[0].position, 1)
        self.assertEqual(simulated.dice_roll, 4)
        self.assertEqual(simulated.remaining_rolls, [])

    def test_winning_choices(self):
        for positions, roll, expected in (
            ([57, 57, 57, 56], 1, [(3,)]),
            ([57, 57, 55, 55], 4, [(2, 3)]),
            ([57, 57, 56, 56], 1, []),  # Each candidate finishes only one piece.
            ([57, 57, 57, 55], 1, []),
            ([0, 0, 0, 0], 3, []),
        ):
            with self.subTest(positions=positions, roll=roll):
                state = initial_state(4)
                state.current_player_index = 2  # Also check a player other than red.
                for piece, position in zip(state.players[2].pieces, positions):
                    piece.position = position
                state.dice_roll = roll
                moves = legal_moves(state, roll)
                before, original_moves = deepcopy(state), deepcopy(moves)
                winning = PersonalAgent().winning_moves(state, moves)
                self.assertEqual([move.piece_ids for move in winning], expected)
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)

    def test_safe_square_departure(self):
        # Red starts on safe square 14; Yellow relative 40 shares it and can follow.
        cases = (
            ("exposed departure, safe alternative", [(0, 0, 14), (0, 1, 53), (2, 0, 40)], 2, [(1,)]),
            ("only exposed departure", [(0, 0, 14), (2, 0, 40)], 2, []),
            ("departure not exposed", [(0, 0, 14)], 2, []),
            ("unsafe origin", [(0, 0, 15), (2, 0, 40)], 2, []),
            ("pair and splits exposed", [(0, 0, 14), (0, 1, 14), (0, 2, 53), (2, 0, 40), (2, 1, 40)], 4, [(2,)]),
            ("alternative also threatened", [(0, 0, 14), (0, 1, 30), (2, 0, 40), (1, 0, 15)], 2, []),
        )
        for name, placements, roll, expected in cases:
            with self.subTest(case=name):
                state = initial_state(4)
                state.dice_roll = roll
                for player_id, piece_id, position in placements:
                    state.players[player_id].pieces[piece_id].position = position
                moves = legal_moves(state, roll)
                before, original_moves = deepcopy(state), deepcopy(moves)
                chosen = PersonalAgent().safe_square_departure(state, moves)
                self.assertEqual([move.piece_ids for move in chosen], expected)
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)

        self.assertEqual(PersonalAgent().safe_square_departure(initial_state(4), []), [])

    def test_pair_splitting_moves(self):
        # Only single moves that leave a friendly piece alone on an unsafe square split a pair.
        cases = (
            ("pair on unsafe square, lone piece", 0, [(0, 0, 3), (0, 1, 3), (0, 2, 20)], 2, [(0,), (1,)]),
            ("two pairs", 0, [(0, 0, 3), (0, 1, 3), (0, 2, 20), (0, 3, 20)], 2, [(0,), (1,), (2,), (3,)]),
            ("pair on safe square", 0, [(0, 0, 9), (0, 1, 9)], 2, []),
            ("pair in private lane", 0, [(0, 0, 53), (0, 1, 53)], 2, []),
            ("lone pieces only", 0, [(0, 0, 3), (0, 1, 20)], 2, []),
            ("yard pieces share position 0", 0, [], 6, []),
            ("green pair maps to unsafe square 16", 1, [(1, 0, 3), (1, 1, 3)], 2, [(0,), (1,)]),
        )
        for name, current, placements, roll, expected in cases:
            with self.subTest(case=name):
                state = initial_state(4)
                state.current_player_index = current
                state.dice_roll = roll
                for player_id, piece_id, position in placements:
                    state.players[player_id].pieces[piece_id].position = position
                moves = legal_moves(state, roll)
                before, original_moves = deepcopy(state), deepcopy(moves)
                splitting = PersonalAgent().pair_splitting_moves(state, moves)
                self.assertEqual([move.piece_ids for move in splitting], expected)
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)

        self.assertEqual(PersonalAgent().pair_splitting_moves(initial_state(4), []), [])

    def test_pair_forming_moves(self):
        # Only single moves landing on a friendly single on an unsafe shared square form a pair.
        cases = (
            ("join friend on unsafe square", 0, [(0, 0, 5), (0, 1, 8)], 3, [(0,)]),
            ("join friend on safe square", 0, [(0, 0, 5), (0, 1, 9)], 4, []),
            ("land on empty square", 0, [(0, 0, 5), (0, 1, 20)], 3, []),
            ("split one pair to form another", 0, [(0, 0, 4), (0, 1, 4), (0, 2, 6)], 2, [(0,), (1,)]),
            ("join friend in private lane", 0, [(0, 0, 50), (0, 1, 53)], 3, []),
            ("release beside friend on start square", 0, [(0, 1, 1)], 6, []),
            ("green maps to unsafe squares", 1, [(1, 0, 5), (1, 1, 8)], 3, [(0,)]),
        )
        for name, current, placements, roll, expected in cases:
            with self.subTest(case=name):
                state = initial_state(4)
                state.current_player_index = current
                state.dice_roll = roll
                for player_id, piece_id, position in placements:
                    state.players[player_id].pieces[piece_id].position = position
                moves = legal_moves(state, roll)
                before, original_moves = deepcopy(state), deepcopy(moves)
                forming = PersonalAgent().pair_forming_moves(state, moves)
                self.assertEqual([move.piece_ids for move in forming], expected)
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)

        self.assertEqual(PersonalAgent().pair_forming_moves(initial_state(4), []), [])

    def test_holds_back_opponent(self):
        # Does an opponent single have this square within its next 1–6 shared-track steps?
        cases = (
            ("yellow 3 behind", [(2, 0, 31)], 8, True),       # Yellow 31 is square 5.
            ("yellow exactly 6 behind", [(2, 0, 28)], 8, True),  # Square 2; a 6 reaches 8.
            ("yellow 7 behind", [(2, 0, 27)], 8, False),      # Square 1; at most square 7.
            ("opponent ahead", [(2, 0, 35)], 8, False),
            ("green turns into its home lane", [(1, 0, 49)], 13, False),  # Square 10; route ends at 12.
            ("own piece ignored", [(0, 0, 5)], 8, False),
            ("opponent in yard", [], 8, False),
            ("opponent pair is not a single", [(2, 0, 31), (2, 1, 31)], 8, False),
            ("single behind despite another pair", [(2, 0, 31), (2, 1, 31), (1, 0, 44)], 8, True),
        )
        for name, placements, square, expected in cases:
            with self.subTest(case=name):
                state = initial_state(4)
                for player_id, piece_id, position in placements:
                    state.players[player_id].pieces[piece_id].position = position
                before = deepcopy(state)
                self.assertEqual(PersonalAgent().holds_back_opponent(state, 0, square), expected)
                self.assertEqual(state, before)

    def test_blockade_preference(self):
        # Useful forming first; otherwise keep existing unsafe pairs; otherwise no preference.
        cases = (
            ("form pair holding yellow back", [(0, 0, 5), (0, 1, 8), (2, 0, 28)], 3, [(0,)]),
            ("form pair nobody behind", [(0, 0, 5), (0, 1, 8)], 3, []),
            ("opponent pair does not justify forming", [(0, 0, 5), (0, 1, 8), (2, 0, 28), (2, 1, 28)], 3, []),
            ("keep existing pair", [(0, 0, 3), (0, 1, 3), (0, 2, 20)], 2, [(2,), (0, 1)]),
            ("every move splits", [(0, 0, 3), (0, 1, 3)], 3, []),
            ("forming by splitting is not preferred", [(0, 0, 4), (0, 1, 4), (0, 2, 6), (2, 0, 29)], 2, [(2,), (0, 1)]),
        )
        for name, placements, roll, expected in cases:
            with self.subTest(case=name):
                state = initial_state(4)
                state.dice_roll = roll
                for player_id, piece_id, position in placements:
                    state.players[player_id].pieces[piece_id].position = position
                moves = legal_moves(state, roll)
                before, original_moves = deepcopy(state), deepcopy(moves)
                preferred = PersonalAgent().blockade_preference(state, moves)
                self.assertEqual([move.piece_ids for move in preferred], expected)
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)

        self.assertEqual(PersonalAgent().blockade_preference(initial_state(4), []), [])

    def test_advance_setting_chooses_last_or_front_piece(self):
        cases = (
            ("front piece", [(0, 0, 10), (0, 1, 30)], 3, [(0,)], [(1,)]),
            ("order does not matter", [(0, 0, 30), (0, 1, 10)], 3, [(1,)], [(0,)]),
            ("front move exposed", [(0, 0, 5), (0, 1, 30), (1, 0, 16)], 2, [(0,)], [(0,)]),
            ("tied pair", [(0, 0, 5), (0, 1, 5)], 2, [(0,), (1,), (0, 1)], [(0,), (1,), (0, 1)]),
            ("nothing on track", [(0, 0, 53)], 2, [], []),
        )
        for name, placements, roll, last, front in cases:
            with self.subTest(case=name):
                state = initial_state(4)
                state.dice_roll = roll
                for player_id, piece_id, position in placements:
                    state.players[player_id].pieces[piece_id].position = position
                moves = legal_moves(state, roll)
                before = deepcopy(state)
                for agent, expected in (
                    (PersonalAgent(), last),
                    (PersonalAgent(advance="last"), last),
                    (PersonalAgent(advance="front"), front),
                ):
                    result = agent.trailing_piece_moves(state, moves)
                    self.assertEqual([move.piece_ids for move in result], expected)
                self.assertEqual(state, before)

    def test_agent_versions_and_invalid_advance(self):
        self.assertEqual(make_agent("personal", 1).advance, "last")
        self.assertEqual(make_agent("personal_v2", 1).advance, "front")
        for invalid in ("frnt", "Front", "", None):
            with self.subTest(advance=invalid), self.assertRaises(ValueError):
                PersonalAgent(1, advance=invalid)

    def test_trailing_piece_moves(self):
        # Among safe moves starting on the shared track, keep those moving the furthest-behind piece.
        cases = (
            ("both safe", 0, [(0, 0, 5), (0, 1, 30)], 3, [(0,)]),
            ("order does not matter", 0, [(0, 0, 30), (0, 1, 5)], 3, [(1,)]),
            ("trailing move exposed", 0, [(0, 0, 5), (0, 1, 30), (2, 0, 28)], 3, [(1,)]),
            ("no safe move", 0, [(0, 0, 5), (2, 0, 28)], 3, []),
            ("tied pair keeps singles and pair", 0, [(0, 0, 5), (0, 1, 5)], 2, [(0,), (1,), (0, 1)]),
            ("deployment ignored", 0, [(0, 0, 20)], 6, [(0,)]),
            ("private lane ignored", 0, [(0, 0, 53), (0, 1, 20)], 2, [(1,)]),
            ("only private lane", 0, [(0, 0, 53)], 2, []),
            ("home entry starts on track", 0, [(0, 0, 50)], 3, [(0,)]),
            ("another color", 2, [(2, 0, 5), (2, 1, 30)], 3, [(0,)]),
        )
        for name, current, placements, roll, expected in cases:
            with self.subTest(case=name):
                state = initial_state(4)
                state.current_player_index = current
                state.dice_roll = roll
                for player_id, piece_id, position in placements:
                    state.players[player_id].pieces[piece_id].position = position
                moves = legal_moves(state, roll)
                before, original_moves = deepcopy(state), deepcopy(moves)
                trailing = PersonalAgent().trailing_piece_moves(state, moves)
                self.assertEqual([move.piece_ids for move in trailing], expected)
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)

        self.assertEqual(PersonalAgent().trailing_piece_moves(initial_state(4), []), [])

    def test_threatened_advancement(self):
        # Applies only when every legal move takes a threatened piece to another threatened square.
        cases = (
            ("advance most progressed", 0, [(0, 0, 5), (0, 1, 30), (2, 0, 28), (1, 0, 15)], 3, [(1,)]),
            ("order does not matter", 0, [(0, 0, 30), (0, 1, 5), (2, 0, 28), (1, 0, 15)], 3, [(0,)]),
            ("only one threatened move", 0, [(0, 0, 5), (2, 0, 28)], 3, [(0,)]),
            ("one move reaches safety", 0, [(0, 0, 5), (0, 1, 30), (2, 0, 30), (1, 0, 15)], 5, []),
            ("currently safe piece", 0, [(0, 0, 14), (2, 0, 40)], 2, []),
            ("tied pair keeps singles and pair", 0, [(0, 0, 5), (0, 1, 5), (2, 0, 30), (2, 1, 30)], 2, [(0,), (1,), (0, 1)]),
            ("deployment available", 0, [(0, 0, 5), (2, 0, 30)], 6, []),
            ("private lane move available", 0, [(0, 0, 5), (0, 1, 53), (2, 0, 28)], 3, []),
            ("another color", 2, [(2, 0, 5), (0, 0, 28)], 3, [(0,)]),
        )
        for name, current, placements, roll, expected in cases:
            with self.subTest(case=name):
                state = initial_state(4)
                state.current_player_index = current
                state.dice_roll = roll
                for player_id, piece_id, position in placements:
                    state.players[player_id].pieces[piece_id].position = position
                moves = legal_moves(state, roll)
                before, original_moves = deepcopy(state), deepcopy(moves)
                advancing = PersonalAgent().threatened_advancement(state, moves)
                self.assertEqual([move.piece_ids for move in advancing], expected)
                self.assertEqual(state, before)
                self.assertEqual(moves, original_moves)

        self.assertEqual(PersonalAgent().threatened_advancement(initial_state(4), []), [])
