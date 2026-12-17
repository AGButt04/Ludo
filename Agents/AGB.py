import random
from copy import deepcopy
from Game.models import GameState, Move
from Game.engine import play_turn
from Game.rules import has_won, get_move_pieces, to_absolute, is_safe_square, legal_moves, move_destination
from Game.constants import TRACK_START, TRACK_END, YARD, HOME_START, FINISHED

# Rule 3: first relative position above halfway, since (27 - 1) / 51 > 50%.
# Agreed November 16; no integer position is exactly halfway.
HALFWAY = 27

class PersonalAgent:
    def __init__(self, seed: int | None = None, advance="last"):
        if advance not in ("last", "front"):
            raise ValueError("The advance parameter has to be either 'front' or 'last'.")

        self.rng = random.Random(seed)
        self.advance = advance

    def choose_move(self, state, moves):
        if not moves:
            return None

        priorities = [
            self.winning_moves,
            self.win_preventing_moves,
            self.advanced_protection,
            self.capture_or_deployment,
            self.capture_or_home_entry,
            self.deployment_or_protection,
            self.safe_square_departure,
            self.blockade_preference,
            self.trailing_piece_moves,
            self.threatened_advancement
        ]

        for helper in priorities:
            result = helper(state, moves)

            if result:
                return self.rng.choice(result)

        return self.rng.choice(moves)

    def simulate_move(self, state: GameState, move: Move) -> GameState:
        state_copy = deepcopy(state)
        play_turn(state_copy, move)

        return state_copy

    # Rule 1: Take an immediate winning move whenever possible.
    def winning_moves(self, state, moves) -> list[Move]:
        win_moves = []
        player_id = state.current_player().player_id

        for move in moves:
            state_copy = self.simulate_move(state, move)

            if has_won(state_copy, player_id):
                win_moves.append(move)

        return win_moves

    # Emergency priority: Prevent an immediate opponent win.
    def immediate_winning_threats(self, state, player_id=None):
        if player_id is None:
            player_id = state.current_player().player_id

        for participant in state.players:
            if has_won(state, participant.player_id):
                return []

        # Did this opponent finish all four pieces with the move?
        def opponent_won(result_state, opponent):
            return has_won(result_state, opponent.player_id)

        return self.opponent_outcomes(state, player_id, opponent_won)

    def win_preventing_moves(self, state, moves):
        player_id = state.current_player().player_id
        preventing = []

        if not self.immediate_winning_threats(state, player_id):
            return preventing

        for move in moves:
            result_state = self.simulate_move(state, move)
            threats = self.immediate_winning_threats(result_state, player_id)

            if not threats:
                preventing.append(move)

        return preventing

    # Shared threat helper (Rules 2, 4, 5, 6): which (opponent, roll) pairs could
    # capture this piece with one roll? Empty when it is off the track or safe.
    def capture_threats(self, state, player_id, piece_id) -> list[tuple[int, int]]:
        player, pieces = get_move_pieces(
            state, Move(player_id, (piece_id, ))
        )

        target = pieces[0]

        for participant in state.players:
            if has_won(state, participant.player_id):
                return []

        if not TRACK_START <= target.position <= TRACK_END:
            return []

        square = to_absolute(player.color, target.position)

        if is_safe_square(square):
            return []

        # Was our target piece sent back to the yard by the move?
        def target_captured(result_state, opponent):
            _, pieces_after = get_move_pieces(
                result_state, Move(player_id, (piece_id, ))
            )
            return pieces_after[0].position == YARD

        return self.opponent_outcomes(state, player_id, target_captured)

    # Shared helper: try every opponent's legal moves for each roll 1–6.
    # Record (opponent_id, roll) once per roll when any move makes check() true.
    def opponent_outcomes(self, state, player_id, check):
        outcomes = []

        for index, opponent in enumerate(state.players):
            if opponent.player_id == player_id:
                continue

            opponent_state = deepcopy(state)
            opponent_state.current_player_index = index
            opponent_state.remaining_rolls = []

            for roll in range(1, 7):
                opponent_state.dice_roll = roll

                for move in legal_moves(opponent_state, roll):
                    result_state = self.simulate_move(opponent_state, move)

                    if check(result_state, opponent):
                        outcomes.append((opponent.player_id, roll))
                        break

        return outcomes

    # Rule 2: Protect the most advanced threatened piece that can be saved.
    def threatened_pieces(self, state):
        player = state.current_player()
        threatened = []

        for piece in player.pieces:
            threats = self.capture_threats(
                state, player.player_id, piece.piece_id
            )

            if threats:
                threatened.append(piece)

        threatened.sort(key=lambda piece: piece.position, reverse=True)
        return threatened

    def protective_moves(self, state, moves, minimum_position=TRACK_START):
        for piece in self.threatened_pieces(state):
            # Sorted most-advanced first, so every later piece is also below the minimum.
            if piece.position < minimum_position:
                break

            saving_moves = []

            for move in moves:
                after = self.simulate_move(state, move)
                threats = self.capture_threats(after, piece.player_id, piece.piece_id)

                if not threats:
                    saving_moves.append(move)

            # Stop at the most advanced piece that can be saved; try lower ones otherwise.
            if saving_moves:
                return saving_moves

        return []

    def advanced_protection(self, state, moves):
        return self.protective_moves(state, moves, HALFWAY)

    # Rule 3: Prefer deployment unless a threatened piece above halfway can be saved.
    def deployment_moves(self, state, moves):
        deploying = []

        for move in moves:
            _, pieces = get_move_pieces(state, move)

            # Legal deployment moves select one piece in the yard.
            if len(pieces) == 1 and pieces[0].position == YARD:
                deploying.append(move)

        return deploying

    def deployment_or_protection(self, state, moves):
        deploying = self.deployment_moves(state, moves)

        if deploying:
            protecting = self.protective_moves(state, moves, HALFWAY)

            # An advanced piece that can be saved beats deployment.
            if protecting:
                return protecting

            return deploying

        # Without deployment, protect any savable piece.
        return self.protective_moves(state, moves)

    # Rule 4: Prefer safe pair captures, then the most advanced captured opponent.
    def captured_pieces(self, state, move):
        after = self.simulate_move(state, move)
        captured = []

        for player in state.players:
            if player.player_id == move.player_id:
                continue

            for piece in player.pieces:
                _, pieces_after = get_move_pieces(
                    after, Move(player.player_id, (piece.piece_id, ))
                )

                if piece.position != YARD and pieces_after[0].position == YARD:
                    captured.append(piece)

        return captured

    # Simulate each move once; keep (move, captured pieces) for moves that capture.
    # A list of pairs, because a Move cannot be a dictionary key.
    def capture_results(self, state, moves):
        results = []

        for move in moves:
            captured = self.captured_pieces(state, move)

            if captured:
                results.append((move, captured))

        return results

    def capture_moves(self, state, moves):
        return [move for move, _ in self.capture_results(state, moves)]

    def safe_capture_moves(self, state, moves):
        captures = self.capture_moves(state, moves)
        return self.safe_moves(state, captures)

    def preferred_capture_moves(self, state, moves):
        # Simulate each capture once, then keep only the safe ones with their pieces.
        captures = self.capture_results(state, moves)
        safe = self.safe_moves(state, [move for move, _ in captures])
        safe_captures = [(move, captured) for move, captured in captures if move in safe]

        pair_captures = []

        for move, captured in safe_captures:
            if len(captured) == 2:
                pair_captures.append((move, captured))

        candidates = pair_captures if pair_captures else safe_captures
        best_moves = []
        best_progress = -1

        # Keep every move tied for the most advanced captured opponent.
        for move, captured in candidates:
            progress = captured[0].position

            if progress > best_progress:
                best_progress = progress
                best_moves = [move]
            elif progress == best_progress:
                best_moves.append(move)

        return best_moves

    # Rule 5: Save threatened home entrants; otherwise prefer safe captures,
    # then home entry.
    def home_entry_moves(self, state, moves):
        entering = []

        for move in moves:
            after = self.simulate_move(state, move)
            _, pieces_before = get_move_pieces(state, move)
            _, pieces_after = get_move_pieces(after, move)

            for before, after_piece in zip(pieces_before, pieces_after):
                if (
                    TRACK_START <= before.position <= TRACK_END
                    and HOME_START <= after_piece.position <= FINISHED
                ):
                    entering.append(move)
                    break

        return entering

    def threatened_entry_moves(self, state, home_moves):
        threatened_entry_moves = []

        for move in home_moves:
            _, pieces = get_move_pieces(state, move)

            for piece in pieces:
                threats = self.capture_threats(state, move.player_id, piece.piece_id)

                if threats:
                    threatened_entry_moves.append(move)
                    break

        return threatened_entry_moves

    def capture_or_home_entry(self, state, moves):
        home_moves = self.home_entry_moves(state, moves)
        threatened_entry_moves = self.threatened_entry_moves(state, home_moves)

        # Rescuing a threatened piece into the home lane comes first.
        if threatened_entry_moves:
            return threatened_entry_moves

        captures = self.preferred_capture_moves(state, moves)
        return captures or home_moves

    def capture_or_deployment(self, state, moves):
        deploying = self.deployment_moves(state, moves)
        if not deploying:
            return []

        capture_moves = self.preferred_capture_moves(state, moves)
        if not capture_moves:
            return []

        home_moves = self.home_entry_moves(state, moves)
        threatened_entry_moves = self.threatened_entry_moves(state, home_moves)

        if threatened_entry_moves:
            return []

        captures = self.captured_pieces(state, capture_moves[0])
        if captures[0].position >= HALFWAY:
            return capture_moves

        return deploying

    # Rule 6: Avoid leaving a safe square exposed when a useful safe alternative exists.
    def exposed_safe_square_moves(self, state, moves):
        exposed = []

        for move in moves:
            player, pieces = get_move_pieces(state, move)
            after = self.simulate_move(state, move)

            # Only pieces that started on a shared safe square can be "exposed".
            for piece in pieces:
                if not TRACK_START <= piece.position <= TRACK_END:
                    continue

                square = to_absolute(player.color, piece.position)
                if is_safe_square(square):
                    threats = self.capture_threats(after, piece.player_id, piece.piece_id)

                    if threats:
                        exposed.append(move)
                        break

        return exposed

    # Moves whose moved pieces are unthreatened afterward (other pieces not checked).
    def safe_moves(self, state, moves):
        safe = []

        for move in moves:
            after = self.simulate_move(state, move)
            is_safe = True

            for piece_id in move.piece_ids:
                threats = self.capture_threats(after, move.player_id, piece_id)

                if threats:
                    is_safe = False
                    break

            if is_safe:
                safe.append(move)

        return safe

    def safe_square_departure(self, state, moves):
        exposed_moves = self.exposed_safe_square_moves(state, moves)

        if not exposed_moves:
            return []

        alternatives = [move for move in moves if move not in exposed_moves]
        safe_alternatives = self.safe_moves(state, alternatives)

        return safe_alternatives

    # Rule 7: Keep useful blockades; form pairs that hold opponents back.
    # Shared Rule 7 check: is another friendly piece at this unsafe shared-track position?
    def friend_on_unsafe_square(self, player, piece_id, position):
        if not TRACK_START <= position <= TRACK_END:
            return False

        square = to_absolute(player.color, position)
        if is_safe_square(square):
            return False

        for other in player.pieces:
            if other.piece_id != piece_id and other.position == position:
                return True

        return False

    # Single moves that leave a friendly piece alone on an unsafe square.
    def pair_splitting_moves(self, state, moves):
        splitting_moves = []

        for move in moves:
            player, pieces = get_move_pieces(state, move)

            if len(pieces) != 1:
                continue

            piece = pieces[0]

            # Check the square the piece is leaving.
            if self.friend_on_unsafe_square(player, piece.piece_id, piece.position):
                splitting_moves.append(move)

        return splitting_moves

    # Single moves that land on a friendly piece on an unsafe square.
    def pair_forming_moves(self, state, moves):
        forming_moves = []

        for move in moves:
            player, pieces = get_move_pieces(state, move)

            if len(pieces) != 1:
                continue

            piece = pieces[0]
            destination = move_destination(state, move, state.dice_roll)

            # Check the square the piece is landing on.
            if self.friend_on_unsafe_square(player, piece.piece_id, destination):
                forming_moves.append(move)

        return forming_moves

    # True if a lone opponent piece could reach this square with one roll of 1–6.
    def holds_back_opponent(self, state, player_id, square):
        for opponent in state.players:
            if opponent.player_id == player_id:
                continue

            for piece in opponent.pieces:
                if not TRACK_START <= piece.position <= TRACK_END:
                    continue

                # Only lone opponent pieces count; intact pairs can pass blockades.
                if any(other.piece_id != piece.piece_id and other.position == piece.position
                       for other in opponent.pieces):
                    continue

                for roll in range(1, 7):
                    destination = piece.position + roll

                    # Past the shared track, to_absolute returns None, so home-lane routes never match.
                    if destination <= FINISHED:
                        if to_absolute(opponent.color, destination) == square:
                            return True

        return False

    # Useful pair-forming moves first; otherwise avoid splitting; otherwise no preference.
    def blockade_preference(self, state, moves):
        splitting = self.pair_splitting_moves(state, moves)
        keeping = [move for move in moves if move not in splitting]
        forming = self.pair_forming_moves(state, keeping)
        useful_forming = []
        player = state.current_player()

        for move in forming:
            destination = move_destination(state, move, state.dice_roll)
            square = to_absolute(player.color, destination)

            if self.holds_back_opponent(state, player.player_id, square):
                useful_forming.append(move)

        if useful_forming:
            return useful_forming

        if splitting and keeping:
            return keeping

        return []

    # Rule-8: Among safe moves, advance the last piece (v1) or the front piece (v2).
    def trailing_piece_moves(self, state, moves):
        track_moves = []

        for move in self.safe_moves(state, moves):
            _, pieces = get_move_pieces(state, move)

            if TRACK_START <= pieces[0].position <= TRACK_END:
                track_moves.append((move, pieces[0].position))

        if not track_moves:
            return []

        positions = [position for _, position in track_moves]
        target = min(positions) if self.advance == "last" else max(positions)

        return [move for move, position in track_moves if position == target]

    # If every move leaves a threatened piece threatened, advance the most progressed.
    def threatened_advancement(self, state, moves):
        if not moves:
            return []

        track_moves = []
        highest_position = 0

        for move in moves:
            _, pieces = get_move_pieces(state, move)
            current_position = pieces[0].position
            threats_before = self.capture_threats(state, move.player_id, pieces[0].piece_id)

            after = self.simulate_move(state, move)
            threats_after = self.capture_threats(after, move.player_id, pieces[0].piece_id)

            if not threats_before or not threats_after:
                return []

            highest_position = max(highest_position, current_position)
            track_moves.append((move, current_position))

        highest_moves = [move for move, position in track_moves if position == highest_position]
        return highest_moves
