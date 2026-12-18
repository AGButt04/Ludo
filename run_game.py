from Game.models import initial_state, GameResult
from Game.dice import Dice
from Agents.random_agent import RandomAgent
from Game.rules import legal_moves, has_won
from Game.engine import play_turn, roll_turn, forfeit_turn
from Game.errors import InvalidMoveError, AgentRetryLimitError
from copy import deepcopy
from Game.audit import snapshot_state, make_transition
from dataclasses import asdict
from Agents.AGB import PersonalAgent
from Agents.simple_agent import SimpleAgent
from Agents.hunter_agent import HunterAgent
from Agents.guardian_agent import GuardianAgent

def make_agent(agent_type, seed):
    if agent_type == "random":
        return RandomAgent(seed)
    if agent_type == "personal":
        return PersonalAgent(seed)
    if agent_type == "personal_v2":
        return PersonalAgent(seed, advance="front")
    if agent_type == "simple":
        return SimpleAgent(seed)
    if agent_type == "hunter":
        return HunterAgent(seed)
    if agent_type == "guardian":
        return GuardianAgent(seed)

    raise ValueError('Agent type must be either "random", "personal", "personal_v2", "simple", "hunter", or "guardian".')

def run_game(num_players=4, seed=0, max_turns=10000, starting_player_index = 0, trace=None, agent_types=None) -> GameResult:
    if agent_types is None:
        agent_types = ["random"] * num_players
    if len(agent_types) != num_players:
        raise ValueError("The agent types must be equal to number of players.")
    if type(seed) is not int:
        raise TypeError("Seed must be an integer.")
    if type(max_turns) is not int:
        raise TypeError("Max turns must be an integer.")
    if max_turns <= 0:
        raise ValueError("Max turns has to be positive.")

    state = initial_state(num_players)

    if type(starting_player_index) is not int:
        raise TypeError("Starting player index must be an integer.")
    if not 0 <= starting_player_index < len(state.players):
        raise ValueError("Starting player index must identify a participating seat.")

    state.current_player_index = starting_player_index
    dice = Dice(seed)
    agents = {}

    game_result = GameResult(
        winner_id=None,
        seed=seed,
        num_players=num_players,
        starting_player_index=starting_player_index,
        max_turns=max_turns,
        turns_played=0,
        moves_played=0,
        truncated=False,
        invalid_choices=0,
        forfeited_turns=0,
        agent_types=list(agent_types)
    )


    for index, player in enumerate(state.players):
        agent = make_agent(agent_types[index], seed + 1 + player.player_id)
        agents[player.player_id] = agent

    if trace is not None:
        trace.append({
            "event": "start", "trace_version": 2, "seed": seed,
            "num_players": num_players, "starting_player_index": starting_player_index,
            "max_turns": max_turns, "agent_types": list(agent_types),
            "max_invalid_attempts": 3, "invalid_action_policy": "forfeit_remaining_turn",
            "state": snapshot_state(state),
        })

    for turn in range(max_turns):
        before_roll = snapshot_state(state) if trace is not None else None
        rolls = roll_turn(state, dice)

        if trace is not None:
            trace.append({
                "event": "roll",
                "rolls": rolls,
                "cancelled": rolls == [6, 6, 6],
                "before": before_roll,
                "after": snapshot_state(state),
                "turn": turn + 1,
            })

        while state.dice_roll is not None:
            current_player = state.current_player()
            agent = agents[current_player.player_id]
            rejections = []

            try:
                moved = play_agent_roll(
                    state, agent, rejections,
                    trace=trace, turn=turn + 1
                )

            except AgentRetryLimitError:

                game_result.invalid_choices += len(rejections)
                game_result.forfeited_turns += 1

                before_forfeit = snapshot_state(state) if trace is not None else None
                forfeit_turn(state)

                if trace is not None:
                    trace.append({"event": "forfeit", "turn": turn + 1,
                                  "before": before_forfeit, "after": snapshot_state(state)
                    })
                break

            game_result.invalid_choices += len(rejections)

            if moved:
                game_result.moves_played += 1

            if has_won(state, current_player.player_id):
                game_result.winner_id = current_player.player_id
                game_result.turns_played = turn + 1
                game_result.truncated = False

                if trace is not None:
                    trace.append({"event": "end", "reason": "winner",
                                  "result": asdict(game_result),
                                  "state": snapshot_state(state)
                    })

                return game_result

    game_result.winner_id = None
    game_result.turns_played = max_turns
    game_result.truncated = True

    if trace is not None:
        trace.append({"event": "end", "reason": "turn_limit",
                      "result": asdict(game_result),
                      "state": snapshot_state(state)
        })

    return game_result

def play_agent_roll(state, agent, rejections: list[str], trace=None, turn=None) -> bool:
    before = snapshot_state(state) if trace is not None else None
    moves = legal_moves(state, state.dice_roll)

    if not moves:
        play_turn(state, None)

        if trace is not None:
            after = snapshot_state(state)
            trace.append(
                make_transition(before, None, after, choices=moves, turn=turn)
            )

        return False

    for attempt in range(3):
        move = agent.choose_move(deepcopy(state), deepcopy(moves))

        try:
            play_turn(state, move)

        except InvalidMoveError as error:

            rejections.append(str(error))
            if trace is not None:
                trace.append({"event": "rejection", "turn": turn,
                              "attempt": attempt + 1, "choice": repr(move),
                              "reason": str(error), "before": before,
                              "after": snapshot_state(state)})
            continue

        if trace is not None:
            after = snapshot_state(state)
            trace.append(
                make_transition(before, move, after, choices=moves, turn=turn)
            )

        return True

    raise AgentRetryLimitError("Three invalid choices for the current roll.")


if __name__ == "__main__":
    result = run_game()

    if result.winner_id is not None:
        print(f"Winner: {result.winner_id} | Turns: {result.turns_played} | Moves: {result.moves_played}")
    else:
        print(f"Turn limit reached | Turns: {result.turns_played} | Moves: {result.moves_played}")
