from copy import deepcopy
from Game.models import GameState, Move
from Game.engine import play_turn
from Game.rules import has_won, get_move_pieces, to_absolute, is_safe_square, legal_moves, move_destination
from Game.constants import TRACK_START, TRACK_END, YARD, HOME_START, FINISHED

# Rule 3: first relative position above halfway, since (27 - 1) / 51 > 50%.
# Agreed November 16; no integer position is exactly halfway.
HALFWAY = 27

class PersonalAgent:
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
    
    # Shared helper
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
            threats =  self.capture_threats(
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
                # Simulate this move.
                sim_state = self.simulate_move(state, move)

                # Check this piece's threats in the resulting state.
                threats = self.capture_threats(sim_state, piece.player_id, piece.piece_id)

                # If none remain, append move to saving_moves.
                if not threats:
                    saving_moves.append(move)

            if saving_moves:
                return saving_moves

        return []
    
    # Rule 3: 
    # Prefer deployment unless a threatened piece above halfway can be saved.
    def deployment_moves(self, state, moves):
        deploying = []

        for move in moves:
            _, pieces = get_move_pieces(state, move)

            # Legal deployment moves select one piece in the yard.
            if len(pieces) == 1 and pieces[0].position == YARD:
                deploying.append(move)
        
        return deploying
    
    def deployment_or_protection(self, state, moves):
        dep_moves = self.deployment_moves(state, moves)

        if dep_moves:
            protect_moves = self.protective_moves(state, moves, HALFWAY)
            
            if protect_moves:
                # Deployment available and advanced piece savable
                return protect_moves
            
            # Deployment available and advanced piece not savable
            return dep_moves

        # Deployment unavailable
        return self.protective_moves(state, moves)

    # Rule 4: 
    # Prefer safe pair captures, then the most advanced opponent within 
    # the capture category.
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
            cap_pieces = self.captured_pieces(state, move)

            if cap_pieces:
                results.append((move, cap_pieces))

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
        safe_captures = [(move, cap) for move, cap in captures if move in safe]

        pair_captures = []

        for move, captured_pieces in safe_captures:
            if len(captured_pieces) == 2:
                pair_captures.append((move, captured_pieces))

        candidates = pair_captures if pair_captures else safe_captures
        best_moves = []
        best_progress = -1

        for move, captured_pieces in candidates:
            # Read the captured pieces' original position.
            progress = captured_pieces[0].position

            # If progress exceeds best_progress, replace best_moves with [move].
            if progress > best_progress:
                best_progress = progress
                best_moves = [move]     
            # If progress equals best_progress, append move.
            elif progress == best_progress:
                best_moves.append(move)

        return best_moves

    # Rule 5:
    # Save threatened home entrants; otherwise prefer safe captures, 
    # then home entry.
    def home_entry_moves(self, state, moves):
        entering = []

        for move in moves:
            after = self.simulate_move(state, move)
            _, before_pieces = get_move_pieces(state, move)
            _, after_pieces = get_move_pieces(after, move)

            for b_p, a_p in zip(before_pieces, after_pieces):
                if  (
                    TRACK_START <= b_p.position <= TRACK_END 
                    and HOME_START <= a_p.position <= FINISHED
                ):
                    entering.append(move)
                    break
        
        return entering
    
    def capture_or_home_entry(self, state, moves):
        home_moves = self.home_entry_moves(state, moves)
        threatened_entry_moves = []

        for move in home_moves:
            _, pieces = get_move_pieces(state, move)

            # Check whether any selected piece is currently threatened.
            for piece in pieces:
                threats = self.capture_threats(state, move.player_id, piece.piece_id)
                
                # If yes, append this move once, then break the piece loop.
                if threats:
                    threatened_entry_moves.append(move)
                    break


        if threatened_entry_moves:
            return threatened_entry_moves
            
        captures = self.preferred_capture_moves(state, moves)     
        return captures or home_moves
    
    # Rule 6: Avoid leaving a safe square exposed when a useful safe alternative exists.
    def exposed_safe_square_moves(self, state, moves):
        exposed = []

        for move in moves:
            player, pieces = get_move_pieces(state, move)
            after = self.simulate_move(state, move)

            # Check selected pieces that started on a shared safe square.
            for piece in pieces:
                if not TRACK_START <= piece.position <= TRACK_END:
                    continue
                
                pos = to_absolute(player.color, piece.position)
                if is_safe_square(pos):
                    threats = self.capture_threats(after, piece.player_id, piece.piece_id)

                    # If one is threatened afterward, append move once and break.
                    if threats:
                        exposed.append(move)
                        break

        return exposed

    def safe_moves(self, state, moves):
        safe = []

        for move in moves:
            after = self.simulate_move(state, move)
            is_safe = True

            # Check each selected piece for threats in 'after'.
            for piece_id in move.piece_ids:
                threats = self.capture_threats(after, move.player_id, piece_id)

                # If any is threatened, set is_safe to False and break.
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

    def holds_back_opponent(self, state, player_id, square):
        players = state.players

        for opponent in players:
            if opponent.player_id == player_id:
                continue
            
            opp_pieces = opponent.pieces
            for piece in opp_pieces:
                if not TRACK_START <= piece.position <= TRACK_END:
                    continue

                # Only lone opponent pieces count; intact pairs can pass blockades.
                if any(other.piece_id != piece.piece_id and other.position == piece.position
                       for other in opp_pieces):
                    continue
                
                for roll in range(1, 7):
                    des = piece.position + roll
                    
                    if des <= FINISHED:
                        if to_absolute(opponent.color, des) == square:
                            return True
        
        return False
    
    def blockade_preference(self, state, moves):
        splitting = self.pair_splitting_moves(state, moves)
        keeping = [move for move in moves if move not in splitting]
        forming = self.pair_forming_moves(state, keeping)
        remains = []
        player = state.current_player()

        for form in forming:
            des = move_destination(state, form, state.dice_roll)
            square = to_absolute(player.color, des)

            if self.holds_back_opponent(state, player.player_id, square):
                remains.append(form)
        
        if remains:
            return remains

        if splitting and keeping:
            return keeping
        
        return []
