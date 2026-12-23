# Ludo RL | How the project fits together

December 23, 2026 · Six selectable agent configurations, ten [official baseline experiments](Findings.md) and the first RL modules.

**How to use this map.** Go one section at a time. For each diagram, read the numbered arrows in the table below it, open the function it names, and find the line that does it. Answer the **Check yourself** questions *before* opening the hidden answers.

> The flowcharts are Mermaid diagrams. GitHub renders them. If Cursor's preview shows plain text, install a Mermaid preview extension, or read the arrow tables, which say the same thing.

[The big picture](#the-big-picture) · [1. One game](#1-one-game) · [2. Inside one move](#2-inside-one-move-legality-and-mutation) · [3. One decision](#3-one-decision-the-agents) · [4. Many games](#4-many-games-experiments) · [5. Files on disk](#5-files-on-disk-saving-loading-traces) · [6. Summaries](#6-summaries) · [File guide](#file-guide) · [Tests](#navigating-the-tests) · [Where RL will fit](#where-rl-will-fit)

## The big picture

Four layers. Each one only talks to the layer below it.

```text
 A  Experiments/batch.py        schedules many games, summarizes them
          │
          ▼
 B  run_game.py                 plays ONE game: roll → ask agent → apply → repeat
          │
          ├──────────────► C  Agents/       "which legal move do I want?"   (chooses)
          │
          └──────────────► D  Game/         "what is legal? what changed?"  (referee)
          │
          ▼
 E  GameResult ──► Experiments/results_io.py ⇄ games.jsonl   (one line per game)
```

| Phase | What happens | Main code |
|---|---|---|
| A | Decide which games to play, with which agents in which seats, and resume safely | `run_experiment`, `game_setup` |
| B | Run the game loop for one game and count turns, moves and errors | `run_game`, `play_agent_roll` |
| C | Pick one legal move | Each agent implements `choose_move(state, moves)`. See Section 3. |
| D | Know the board, decide legality, move pieces and capture | `models.py`, `rules.py`, `engine.py` |
| E | Turn the finished game into a record, save it, load it back, summarize | `GameResult`, `results_io.py`, `summarize_results` |

**The golden rule:** the **engine is the referee, agents only choose.** An agent never moves a piece itself. It returns a `Move`, and the engine checks it and applies it.

## 1. One game

Open [run_game.py](../run_game.py) and find `run_game`. Running `python3 run_game.py` plays one game with four random agents and prints one line (`Winner: 0 | Turns: 505 | Moves: 512` for seed 0). [human_play.py](../human_play.py) runs its own loop with the same engine, with you choosing Red's moves.

### 1a. Setup (before the first roll)

| Step | Line in `run_game` | What it does |
|---|---|---|
| S1 | input checks | `agent_types` defaults to all `"random"` and must have one entry per player. `seed` and `max_turns` must be integers, `max_turns` positive, and the start seat must exist. |
| S2 | `initial_state(num_players)` | Builds a `GameState`: players 0..n-1, each with four pieces at position 0 (the yard). No rolls are pending. |
| S3 | `state.current_player_index = starting_player_index` | Chooses who rolls first. This is a **seat index**, not a color name. |
| S4 | `Dice(seed)` | A private random generator. The same seed gives the same dice sequence, so a game can be replayed exactly. |
| S5 | `make_agent(agent_types[index], seed + 1 + player_id)` | Builds one seeded agent per seat and stores it in `agents[player_id]`. Section 3 lists the six accepted names. |
| S6 | `GameResult(...)` | Creates the record with all counters at 0 and `agent_types` copied in. |
| S7 | `if trace is not None` | Optionally writes a `start` event (trace version 2) with the seed, lineup and starting board. |

### 1b. The loop: one roll at a time

```mermaid
flowchart TD
    R["engine.roll_turn collects dice"] -->|"(1) rolls stored"| C{"Three sixes?"}
    C -->|"(2) yes: cancel turn"| N["Next player"]
    C -->|"(3) no"| L["play_agent_roll asks rules.legal_moves"]
    L -->|"(4) one or more choices"| A["Agent sees copies of state and moves"]
    A -->|"(5) one Move"| P["engine.play_turn resolves one roll"]
    A -->|"(6) 3 illegal choices"| F["forfeit_turn: drop the rest of the turn"]
    L -->|"(7) no choices: pass None"| P
    P -->|"(8) current player has won"| E["Return GameResult"]
    P -->|"(9) another stored roll"| L
    P -->|"(10) no rolls left"| N
    F --> N
    N -->|"(11) below turn limit"| R
    N -->|"(12) limit reached"| T["Return truncated GameResult"]
```

| Arrow | What really happens |
|---|---|
| (1) | `roll_turn(state, dice)` rolls until it gets a non-six or a third six. **All dice are collected before any piece moves.** The first roll goes in `state.dice_roll`, the rest in `state.remaining_rolls`. Example: rolls `[6, 4]` → `dice_roll=6`, `remaining_rolls=[4]`. `turns_played` counts these roll sequences. |
| (2) | Three sixes: `roll_turn` itself clears both roll fields and moves `current_player_index` to the next seat. No piece moves. The runner's `while state.dice_roll is not None` loop doesn't even start. |
| (3) | The runner enters `while state.dice_roll is not None:` and calls `play_agent_roll`, whose first job is `legal_moves(state, state.dice_roll)`. |
| (4) | There is at least one legal move, so the agent is asked: `agent.choose_move(deepcopy(state), deepcopy(moves))`. It gets **copies**, so even a buggy agent can't change the real board. |
| (5) | The chosen `Move` goes to `play_turn(state, move)`, which calls `apply_move` (section 2). If the move is illegal, `InvalidMoveError` is raised, the error is recorded and the agent is asked again **on the same roll**. A valid move adds 1 to `moves_played`. |
| (6) | After 3 illegal choices, `play_agent_roll` raises `AgentRetryLimitError`. The runner adds the rejections to `invalid_choices`, adds 1 to `forfeited_turns`, and calls `forfeit_turn`, which drops the remaining rolls and passes to the next seat. Earlier valid moves in that turn are kept. (Today's agents never trigger this; it protects against future buggy agents.) |
| (7) | No legal move: `play_turn(state, None)` is a **forced pass**. It still uses up the roll. The agent isn't asked, and a player can never pass voluntarily while holding a legal move. |
| (8) | After each resolved roll, the runner checks `has_won(state, current_player.player_id)`: all four pieces at 57. If so, it fills in `winner_id` and `turns_played` and returns. (`play_turn` has already discarded any unused rolls.) |
| (9) | `play_turn` pops the next stored roll into `dice_roll`. **Same player**, so the `while` loop runs again: back to (3). |
| (10) | No stored rolls are left: `play_turn` sets `dice_roll = None` and moves to the next seat. The `while` loop ends. |
| (11) | `for turn in range(max_turns)` starts the next turn: back to (1). |
| (12) | The loop ran `max_turns` times with no winner: `winner_id=None`, `truncated=True`. **A cutoff is not a draw**; it's "we stopped watching". |

**Trace it yourself.** Rolls `[6, 4]`, all of Red's pieces in the yard:

| Moment | `dice_roll` | `remaining_rolls` | Legal moves | Choice | Red piece 0 |
|---|---|---|---|---|---|
| after (1) | 6 | [4] | release piece 0, 1, 2 or 3 | `Move(0, (0,))` | 0 → 1 |
| after (9) | 4 | [] | only piece 0 (yard pieces need a 6) | `Move(0, (0,))` | 1 → 5 |
| after (10) | None | [] | Green's turn starts | | |

That's **one turn, two moves**.

<details><summary>Check yourself (section 1)</summary>

1. Why does the agent get `deepcopy(state)` instead of `state`?
2. Rolls `[6, 6, 6]`: how many moves happen, and who rolls next?
3. Which counter goes up on a forced pass: `turns_played`, `moves_played`, both or neither?

**Answers.**
1. So the agent can't change the real board. Only the engine changes it, after checking.
2. Zero moves. `roll_turn` cancels the turn and passes to the next seat.
3. Neither on its own. `turns_played` counts roll sequences (it went up at (1)), and `moves_played` only counts applied moves.
</details>

## 2. Inside one move: legality and mutation

Two different questions, answered in two different files:
- **"Is this move allowed?"** → [Game/rules.py](../Game/rules.py), `legal_moves`. It only **looks**; it changes nothing.
- **"Make it happen."** → [Game/engine.py](../Game/engine.py), `apply_move`. It **changes** piece positions.

**Positions are relative progress**, not board squares: 0 = yard, 1–51 = shared track, 52–56 = private home lane, 57 = finished. To compare two players, convert with `to_absolute(color, position)`, which gives the shared square 1–52 (or `None` in the yard, home lane or finish). Red starts at square 1, Green 14, Yellow 27, Blue 40. Safe squares: 1, 9, 14, 22, 27, 35, 40, 48.

### 2a. How `legal_moves` builds the list

```mermaid
flowchart TD
    C["(1) Candidates: 4 singles + every stacked pair"] --> O["(2) occupancy map built once"]
    O --> D{"(3) move_destination: is there a destination?"}
    D -->|"no"| X["skip this candidate"]
    D -->|"yes, single"| B{"(4) single_path_blocked?"}
    D -->|"yes, pair"| G{"(5) can_land?"}
    B -->|"blocked"| X
    B -->|"clear"| G
    G -->|"no"| X
    G -->|"yes"| K["(6) keep the Move"]
```

| Step | What it checks |
|---|---|
| (1) | Every piece as a single, plus every two pieces on the same square (not the yard or finish) as a pair. Example: Red pieces 0 and 1 both at 10 → candidates `(0,)`, `(1,)`, `(2,)`, `(3,)`, `(0, 1)`. |
| (2) | `occupancy(state)` maps each shared square to the pieces on it. It's built **once per call** and handed to the path and landing checks: the Nov 28 speed-up. |
| (3) | `move_destination`. **Single:** `destination_for_roll`; leaving the yard needs a 6 and lands on 1, and finishing must be exact (past 57 → no destination). **Pair:** both on the same square, not yard or finish, an **even** roll, and it moves **half** the roll. An odd roll gives a pair no destination, but each piece can still move alone as a single (splitting). |
| (4) | `single_path_blocked`: a single can't pass or land through an **enemy pair on an unsafe square**. Pairs aren't checked here, because pairs may pass pairs. |
| (5) | `can_land`, in order: finish is always fine → at most 2 of your own pieces on one square → home lane is fine → safe squares are fine (opponents can share them) → an empty square is fine → otherwise there are opponents on an unsafe square, and you may land **only if the sizes match** (single on single, pair on pair). That last case is a capture. |
| (6) | The `Move` goes in the list. Nothing has moved yet. |

### 2b. What `apply_move` changes

1. It refuses if the game is over, if it isn't a `Move`, or if it's not the current player's move.
2. It calls `legal_moves` **again** and checks the move is in the list (a pair may list its pieces in either order). Not in the list → `InvalidMoveError`, and **nothing changes**.
3. It finds the destination and its absolute square. If that square is on the shared track **and unsafe**, every opponent piece there goes to the yard (`position = YARD`): the capture.
4. It sets every selected piece's position to the destination.

`play_turn` wraps it: no `Move` allowed (`None`) only when nothing is legal → `apply_move` → won? stop : next stored roll or next player.

### A capture you can reproduce

Run `python3 Check.py`. [Check.py](../Check.py) sets up a board and plays one move directly, without an agent.

| Piece | Relative before | Shared square before | Relative after |
|---|---:|---:|---:|
| Red 0 | 14 | 14 | 16 |
| Green 0 | 3 | 16 | 0 (yard) |

Red rolls 2. Green's relative 3 is shared square 14 + 3 − 1 = **16**. Red's single lands on 16, which isn't a safe square, and Green has a single there: sizes match, so it's a capture.

<details><summary>Check yourself (section 2)</summary>

1. Which function decides the capture is **allowed**? Which one actually sends Green to the yard?
2. Red has a pair on 10 and rolls 3. Can the pair move together?
3. Why does `apply_move` call `legal_moves` again, when the runner already did?

**Answers.**
1. `can_land` allows it (single onto single, unsafe square). `apply_move` sends Green to the yard.
2. No: 3 is odd. Each piece can move 3 alone, which splits the pair.
3. Because the agent might return anything. The referee never trusts the player's claim.
</details>

## 3. One decision: the agents

In [run_game.py](../run_game.py), `play_agent_roll` passes copies to the agent. Every agent has the same method, `choose_move(state, moves)`, and returns one `Move` from `moves`, such as `Move(0, (2,))` for Red's piece 2.

```mermaid
flowchart TD
    M["Copied GameState and legal moves"] -->|"(1)"| R["random_agent.py · RandomAgent"]
    M -->|"(2)"| H["AGB.py · Personal v1 or v2"]
    M -->|"(2b)"| T["Simple, Hunter or Guardian"]
    T -->|"(3b) seeded tie-break"| X
    R -->|"(3) seeded choice"| X["One Move goes back to the runner"]
    H -->|"(4)"| F["Ask the next helper in priority order"]
    F -->|"(5) non-empty list"| S["Seeded choice among those candidates"]
    F -->|"(6) empty, more helpers left"| F
    F -->|"(7) every helper empty"| B["Seeded choice among all legal moves"]
    S --> X
    B --> X
```

| Arrow | What happens |
|---|---|
| (1), (2), (2b) | `make_agent` decided at setup which class sits in this seat. The runner doesn't know or care which one it is; it just calls `choose_move`. |
| (3) | `RandomAgent`: `self.rng.choice(moves)`. Seeded, so the same game gives the same choices. |
| (3b) | Simple, Hunter and Guardian choose from the first applicable preference in the table below. |
| (4) | `PersonalAgent.choose_move` walks through its `priorities` list from the top. Each helper takes `(state, moves)` and returns a list of the moves it prefers. |
| (5) | The **first helper that returns a non-empty list wins**, and the agent picks among that list with its seeded `self.rng.choice`. Later helpers are never asked. |
| (6) | `[]` means "I have no preference here", **not** "pass". Move on to the next helper. |
| (7) | Nobody had a preference: pick any legal move (seeded). So the agent can never return nothing while moves exist. |

| Order | Helper | Question it answers |
|---|---|---|
| 1 | `winning_moves` | Can I win right now? |
| 2 | `win_preventing_moves` | An opponent can win on their next roll: which of my moves removes every such threat? |
| 3 | `advanced_protection` | Can I save a threatened piece at relative 27 or higher (past halfway)? |
| 4 | `capture_or_deployment` | Both a safe capture and a deployment are possible (and no threatened home entrant needs rescue): capture if the captured piece is at 27+ (a major setback for them), **otherwise deploy** |
| 5 | `capture_or_home_entry` | Rescue a threatened home entrant; otherwise a safe capture beats entering home; otherwise enter home |
| 6 | `deployment_or_protection` | Release a piece, or protect a threatened one? (Below halfway, deploying wins.) |
| 7 | `safe_square_departure` | Avoid leaving a safe square onto an exposed one when a safe alternative exists |
| 8 | `blockade_preference` | Keep pairs together on unsafe squares; form a new pair that holds back an opponent single |
| 9 | `trailing_piece_moves` | Among safe track moves, prefer the least advanced piece in v1 or the most advanced in v2. |
| 10 | `threatened_advancement` | Every choice leaves a threatened piece threatened: advance the most-progressed one |

These ten **calls** implement your strategy Rules 1–8. [Personal_Agent_Design.md](Personal_Agent_Design.md) describes the strategy and why. Whole-turn planning (Rule 9) and finishing priorities (Rule 10) are future work.

**Agent selection in [make_agent](../run_game.py)**

| Lineup name | Implementation | Decision order |
|---|---|---|
| `random` | `RandomAgent` | Uniform choice among legal moves |
| `simple` | `SimpleAgent` | Capture → front piece |
| `hunter` | `HunterAgent` | Capture → release → chase the most opposing pieces 1–6 squares ahead on unsafe squares → front piece |
| `guardian` | `GuardianAgent` | Rescue → release → seek shelter on a safe square, with a friend or in home → front piece |
| `personal` | `PersonalAgent(advance="last")` | Default v1 priorities above |
| `personal_v2` | `PersonalAgent(advance="front")` | Same priorities, with the change at step 9 only |

Hunter and Guardian estimate threats by distance. A nearby opponent may still be blocked. Simple borrows capture detection from Personal, and Hunter delegates capture detection and its fallback to Simple. MixedAgent is retired.

**Why does the agent also call the engine?** To ask "what if?" without touching the real game. `simulate_move` makes a `deepcopy`, plays the move on the copy with `play_turn` and returns the copy. `capture_threats` tries every opponent roll 1–6 on such a copy to see whether a piece could be captured. Watch out: `play_turn` on the copy may move to the next seat, so checks after a simulation must pass the **original** player's ID explicitly. The runner applies only the final choice to the real state.

<details><summary>Check yourself (section 3)</summary>

1. `winning_moves` returns `[]` and `win_preventing_moves` returns two moves. What does `capture_or_deployment` return?
2. Why is it a problem if a helper returns `None` instead of `[]`?
3. The personal agent sees `deepcopy(state)`. Why does it make even more copies inside `simulate_move`?

**Answers.**
1. Nothing: it's never called. The second helper already won.
2. `if result:` treats both as "no preference", so it doesn't crash here. But every helper promises a **list**, and other code that loops over or indexes the result would crash on `None`.
3. One copy per "what if?", so that simulating move A doesn't spoil the board for simulating move B.
</details>

## 4. Many games: experiments

Start with `run_experiment` in [Experiments/batch.py](../Experiments/batch.py). It plays games numbered 0 to `target_games - 1`, saves each one as it finishes, and can **stop and resume**.

```mermaid
flowchart TD
    E["run_experiment"] -->|"(1)"| C["run_config.py · prepare_run"]
    C <-->|"(2) create or check settings"| J["config.json"]
    C -->|"(3)"| L["Load existing results if present"]
    L -->|"(4)"| V["Check game IDs, settings, seats and lineups"]
    V -->|"(5)"| G{"Missing game within budget?"}
    G -->|"(6) yes"| S["game_setup rotates agents and starter"]
    S -->|"(7)"| R["run_game returns one GameResult"]
    R -->|"(8)"| W["results_io.py · save_result"]
    W -->|"(9) append one line"| D["games.jsonl"]
    D -.->|"(10) on a later run"| L
    W -->|"(11) next game"| G
    G -->|"(12) no"| A["Return results sorted by seed"]
    A -->|"(13) if you want numbers"| U["summarize_results"]
```

| Arrow | What happens |
|---|---|
| (1) | `lineup` defaults to all `"random"`. `prepare_run(run_dir, base_seed, num_players, max_turns, lineup)` checks the types and that the lineup has one string per seat. |
| (2) | It builds the config: settings, `"schema_version": 3`, `"agent_lineup"`, `"starting_seat_policy": "rotate_after_agent_cycle"`, and more. **New run:** writes `config.json` (and refuses if a `games.jsonl` exists with no config, since nobody knows its settings). **Existing run:** the saved config must match **exactly**, types included, or it raises "Use a new run directory". So an old schema-2 run can't be resumed under the new rotation rule. |
| (3) | If `games.jsonl` exists, `load_results` reads it (section 5). |
| (4) | For each saved game: `game_id = seed - base_seed` must be in range; player count and turn limit must match; the start seat and `agent_types` must equal what `game_setup(game_id, lineup)` says; no game may appear twice. Any problem → `ValueError` before anything new is played. |
| (5) | Loop over `range(target_games)`, skip saved games, stop after `max_new_games` new games if that's set. |
| (6) | `game_setup(game_id, lineup)` returns `(agent_types, starting_seat)`: `shift = game_id % n` rotates the lineup, and `starting_seat = (game_id // n) % n` moves the starter every n games. See the table below. |
| (7) | `run_game(seed=base_seed + game_id, starting_player_index=starting_seat, agent_types=agent_types)`. |
| (8), (9) | `save_result` validates and appends one line, **immediately**, so a crash loses at most the current game. |
| (10) | Dashed: not in this run. The next call to `run_experiment` reads those lines back at (3). |
| (11) | On to the next missing game. |
| (12) | All games done (or budget used): sort by seed and return them. |
| (13) | The summary is a separate call; see section 6. |

**The rotation, with lineup `["personal", "random", "random", "random"]`:**

| game_id | seat 0 | seat 1 | seat 2 | seat 3 | starts |
|---:|---|---|---|---|---:|
| 0 | **personal** | random | random | random | 0 |
| 1 | random | **personal** | random | random | 0 |
| 2 | random | random | **personal** | random | 0 |
| 3 | random | random | random | **personal** | 0 |
| 4 | **personal** | random | random | random | 1 |
| … | | | | | |
| 15 | random | random | random | **personal** | 3 |
| 16 | same as game 0 | | | | 0 |

Every seat-and-starter combination appears once in 16 games, so going first (or sitting in a lucky seat) helps every agent equally. In 2-player games the cycle is 4 games.

`run_batch` is the older, simpler path: random agents only, no config, no resume, and it needs a new output file.

<details><summary>Check yourself (section 4)</summary>

1. A run stops after 20 games. Which file holds the finished games? Which function decides what's still missing?
2. Why does the start seat use `game_id // n` and not `game_id % n`?
3. You resume a run but type the lineup in a different order. What happens?

**Answers.**
1. `games.jsonl` in the run directory. `run_experiment` (its `saved_game_ids` set) decides.
2. With `% n` for both, the agent's seat and the start seat would move together, so the personal agent would **always** go first.
3. `prepare_run` sees the saved `agent_lineup` doesn't match and refuses. Nothing is played or appended.
</details>

## 5. Files on disk: saving, loading, traces

**How does a Python object get into a file and back?** Open [Experiments/results_io.py](../Experiments/results_io.py) and follow one game.

```text
WRITE   GameResult → validate_results → asdict → json.dumps → open(path, "a") → one line
                                                                                   ↓
                                                                              games.jsonl
                                                                                   ↓
READ    results list ← validate_results ← GameResult(**data) ← json.loads ← each nonblank line
```

| Step | What it does | Example |
|---|---|---|
| `validate_results` | Refuses impossible records, such as more moves than 3 per turn, a winner on a cut-off game, or `agent_types` of the wrong length | |
| `asdict(result)` | dataclass → dictionary | `{"winner_id": 1, ..., "agent_types": ["random", "personal", ...]}` |
| `json.dumps(d)` | dictionary → one line of text | `'{"winner_id": 1, ...}'` |
| `open(path, "a")` | `"a"` = **append**: write at the end and never erase earlier games | |
| `json.loads(line)` | one line of text → dictionary | |
| `GameResult(**data)` | `**` unpacks the dictionary into named arguments: `GameResult(winner_id=1, seed=..., ...)`. A missing key → `TypeError` | |

One saved line looks like this (game 1 of a run with `base_seed=1000`; the counts are made up for illustration):

```json
{"winner_id": 1, "seed": 1001, "num_players": 4, "starting_player_index": 0, "max_turns": 10000, "turns_played": 312, "moves_played": 330, "truncated": false, "invalid_choices": 0, "forfeited_turns": 0, "agent_types": ["random", "personal", "random", "random"]}
```

**Old files are never relabeled.** A line saved before a field existed (for example `Results/demo_batch.jsonl`, which predates `invalid_choices`) fails to load with a `TypeError`. It's never quietly filled in with a guess. Files in `Results/` and `Review_Evidence/` are kept as evidence and never overwritten.

**Three kinds of file, three jobs:**

| File | Written by | Holds |
|---|---|---|
| `config.json` | `prepare_run` | The settings of one experiment (one object) |
| `games.jsonl` | `save_result` | One line per **game**: the outcome and counters |
| a trace `.jsonl` | `save_trace` in [Game/audit.py](../Game/audit.py) | One line per **event inside one game**: start (with `agent_types`, trace version 2), rolls, legal choices, moves, rejections, forfeits, before/after board snapshots, end |

To keep a trace: `records = []`, then `run_game(seed=1, trace=records)`, then `save_trace(records, "Results/<new name>.jsonl")`. Saving refuses to overwrite. Traces help explain and check a game; they aren't proof of correctness and aren't an RL replay buffer.

## 6. Summaries

`summarize_results(results)` validates every record, refuses to mix 2-player and 4-player results, and returns:

| Key | Meaning |
|---|---|
| `total_games`, `completed_games`, `cutoffs` | How many games, how many had a winner, how many hit the turn limit |
| `wins_by_player`, `win_rates_completed_games` | Wins **by seat** (player ID = seat). Answers "does a seat have an advantage?" |
| `wins_by_agent` | Wins **by agent type**: the winner's type is `result.agent_types[result.winner_id]` |
| `win_rates_by_agent_seat` | Wins ÷ **seats that type held** in completed games. Directly comparable to the fair baseline of 25% (4 players) or 50% (2 players) |
| `average_turns_all_games`, `average_moves_all_games` | Averages over **all** games, cutoffs included |

Cut-off games count in the totals and averages but are skipped for wins and seats, since nobody could win them.

**Worked example:**

```text
Game A: ["personal","random","random","random"], winner 0  → personal wins
Game B: ["random","personal","random","random"], winner 2  → random wins
Game C: cut off                                            → skipped for wins/seats

wins_by_agent            {"personal": 1, "random": 1}
seats held               personal 1+1 = 2, random 3+3 = 6
win_rates_by_agent_seat  {"personal": 0.5, "random": 0.1667}
```

**Why "per seat"?** Random agents hold three seats in every game. Counting "random won 23 games" against "personal won 41" would compare one seat against three. Dividing by seats held puts both on the same scale: all-random play comes out at about 25%.

<details><summary>Check yourself (section 6)</summary>

1. Why would counting every Red win as a personal-agent win be wrong?
2. An agent type holds seats but never wins. What are its two numbers?

**Answers.**
1. The personal agent rotates seats. It's Red (seat 0) in only 1 of every 4 games.
2. It's absent from `wins_by_agent`, and its rate is `0.0` (thanks to `.get(agent_type, 0)`).
</details>

## File guide

Paths below are relative to `Environment and Implementation/`.

| File | Responsibility | Key names |
|---|---|---|
| `Game/constants.py` | Route bounds, start squares, safe squares | `YARD`, `FINISHED`, `START_SQUARES`, `SAFE_SQUARES` |
| `Game/models.py` | Pieces, players, state, moves, results, a fresh game | `Piece`, `Player`, `GameState`, `Move`, `GameResult`, `initial_state` |
| `Game/dice.py` | Private seeded dice | `Dice.roll` |
| `Game/rules.py` | Validation, relative→absolute squares, destinations, path/landing legality, winning. **Never changes state** | `to_absolute`, `move_destination`, `can_land`, `legal_moves`, `has_won` |
| `Game/engine.py` | Applies moves and captures, collects rolls, resolves one roll, forfeits. **The only code that changes the real board** | `apply_move`, `roll_turn`, `play_turn`, `forfeit_turn` |
| `Game/audit.py` | Board snapshots, transition records, saving traces | `snapshot_state`, `make_transition`, `save_trace` |
| `Game/errors.py` | Invalid-move and retry-limit exceptions | `InvalidMoveError`, `AgentRetryLimitError` |
| `Agents/random_agent.py` | Choose randomly from legal moves | `RandomAgent` |
| `Agents/simple_agent.py` | Baseline heuristic: capture if possible, else move the front piece | `SimpleAgent` |
| [Agents/hunter_agent.py](../Agents/hunter_agent.py) | Pursue targets | `HunterAgent`, `count_targets`, `chase` |
| [Agents/guardian_agent.py](../Agents/guardian_agent.py) | Rescue and shelter | `GuardianAgent`, `defensive_moves`, `shelter` |
| [Agents/helpers.py](../Agents/helpers.py) | Shared move preferences | `release_moves`, `front_moves` |
| [Agents/AGB.py](../Agents/AGB.py) | Personal v1 and v2 share Rules 1–8 | `PersonalAgent.choose_move` |
| [RL/actions.py](../RL/actions.py) | Fixed IDs for the ten moves, and the legal-action mask | `ACTIONS`, `move_to_action`, `action_to_move`, `action_mask` |
| [RL/observations.py](../RL/observations.py) | The board as 19 numbers, learner first | `observation` |
| [RL/rewards.py](../RL/rewards.py) | Sparse reward: win 1, loss -1, otherwise 0 | `reward` |
| `run_game.py` | One automated game: setup, roll loop, copies for agents, retries | `make_agent`, `run_game`, `play_agent_roll` |
| `human_play.py` | You (Red) against three random agents in the terminal | |
| `Experiments/results_io.py` | Validate, append and load game results | `save_result`, `load_results`, `validate_results` |
| `Experiments/run_config.py` | Create or check an experiment's settings | `prepare_run` |
| `Experiments/batch.py` | Seat rotation, resumable runs, the simple batch, summaries | `game_setup`, `run_experiment`, `run_batch`, `summarize_results` |
| `evaluate_personal.py` | The official experiments, run one after another. Finished ones only reprint their summary | `EXPERIMENTS`, `print_summary` |
| `Check.py` | Short capture demo only | |
| `Tests/` | Regression tests | |
| `Docs/` | All project documents; validated results are in [Findings.md](Findings.md) | |
| `Results/`, `Review_Evidence/` | Saved outputs and audit evidence. Never overwrite | |

## Navigating the tests

| Area | Files under `Tests/` |
|---|---|
| Basics and game rules | `test_foundations.py`, `test_rules_validation.py`, `test_legal_moves.py`, `test_engine.py`, `test_turns.py` |
| Agents and experiments | `test_personal_agent.py`, `test_simple_agent.py`, `test_hunter_agent.py`, `test_guardian_agent.py`, `test_agent_helpers.py`, `test_runner.py`, `test_action_recovery.py`, `test_results_io.py`, `test_run_config.py`, `test_experiment.py` |
| RL modules | `test_rl_actions.py`, `test_rl_observations.py`, `test_rl_rewards.py` |
| Audit evidence | `test_audit.py`, `test_trace.py`, and `sampled_legal_choices.py` (a separate audit, not a unit test) |

Run `python3 -B -m unittest discover -s Tests -q` from `Environment and Implementation/` (149 tests on Dec 23). The [sampled audit](../Review_Evidence/README.md) (`python3 -B -m Tests.sampled_legal_choices`) compares whole legal-choice sets with an independent reference over 64 games. Tests show bounded behavior, not that every game is correct or that a strategy is strong. [Rules.md](Rules.md) records the game variant and [Infrastructure_Progress.md](Infrastructure_Progress.md) records completed work.

## Where RL will fit

For evaluation, register a trained policy in `make_agent` with the existing `choose_move(state, moves)` interface. For training, the environment (in progress, `RL/ludo_env.py`) will advance the game until the learner’s next decision or the end of the episode.
- **Observations (built):** a `GameState`, including the pending rolls, as 19 numbers a network can read.
- **Actions with masks (built):** a fixed list of ten single/pair moves, with illegal ones masked out using `legal_moves`.
- **Rewards (sparse version built):** kept separate from the rules: a terminal win/loss. Optional shaping comes later (one factor of the planned 2×2 experiment).
- **Termination vs truncation:** a win ends an episode; a turn-limit cutoff is different and must not be treated as a loss.

Then PPO training, self-play and held-out evaluation. See [Research_Progress.md](Research_Progress.md). None of this is built yet.
