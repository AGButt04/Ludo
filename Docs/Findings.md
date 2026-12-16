# Findings

Official, validated results only. Pilots, plans and opinions do not belong here.
An experiment is added only when its data is saved in `Results/`, checked, and tied to
a commit.

| # | Question | Result | Date |
|---|---|---|---|
| 1 | Does Personal Agent v1 beat random play? | Yes: 60.8% wins vs 25% at equal strength | Dec 16, 2026 |
| 2 | Does Personal Agent v1 beat a simple capture-first heuristic? | Yes: 45.5% vs 25% | Dec 16, 2026 |
| 3 | Is the simple heuristic better than random? | Yes: 37.8% vs 25% | Dec 16, 2026 |

**Together:** Personal Agent v1 > simple heuristic > random. The eight hand-designed
rules add strength beyond "capture if possible, otherwise move the front piece".

## Experiment 1: Personal Agent v1 vs three random agents

**Question:** How often does the hand-designed heuristic agent win against three random
agents in four-player Ludo?

**Prediction (committed before the run):** about 64%.

**Result:** 243 wins in 400 games = **60.8%** (95% CI 55.9-65.4%, Wilson).
Equal strength would be 25%.

| Agent | Seats per game | Wins | Win rate per seat |
|---|---|---|---|
| Personal Agent v1 | 1 | 243 | 60.8% |
| Random | 3 | 157 | 13.1% |

- The personal agent's wins by seat (100 games each): 54, 65, 66, 58.
- Average game: 336 turns, 339 moves.

**Supported claim:** Personal Agent v1 clearly outperforms random play under this
project's rules.

**Not shown:** that it is strong against better opponents, that it plays like its
designer, or which of its rules cause the advantage.

**Setup**

| Item | Value |
|---|---|
| Games | 400, no cutoffs (limit 10,000 turns) |
| Seeds | 20000-20399, one per game |
| Balance | Each of the 16 seat/starting-player combinations played 25 times |
| Rules | `Rules.md`, rules version 1 |
| Game, agent and experiment code | commit `0e213ae` |
| Script | `evaluate_personal.py` |
| Data | `Results/personal_v1_vs_3random_400g_seed20000/` |

**Validation:** all 400 records present with the expected seeds, seats and starting
players; 0 illegal choices, 0 forfeited turns; 8 games replayed from their seeds and
matched exactly.

## Experiment 2: Personal Agent v1 vs three simple agents

**Question:** Do the eight hand-designed rules beat simple common sense? `SimpleAgent`
captures if possible (safe or not), otherwise moves its most advanced movable piece,
with random tie-breaks.

**Prediction (committed before the run):** above 50%. **Not met.**

**Result:** 182 wins in 400 games = **45.5%** (95% CI 40.7-50.4%, Wilson).
Equal strength would be 25%.

| Agent | Seats per game | Wins | Win rate per seat |
|---|---|---|---|
| Personal Agent v1 | 1 | 182 | 45.5% |
| Simple | 3 | 218 | 18.2% |

- The personal agent's wins by seat (100 games each): 39, 46, 52, 45.
- Average game: 330 turns, 297 moves.
- 15.3 points lower than against random agents (95% CI 8.4-22.1).

**Supported claim:** Personal Agent v1 is clearly stronger than this simple heuristic
under this project's rules.

**Not shown:** which rules cause the advantage, or performance against stronger
opponents.

## Experiment 3: Simple agent vs three random agents

**Question:** Is the simple heuristic a meaningful baseline, better than random?

**Prediction (committed before the run):** below Personal Agent v1's 60.8%. **Met.**

**Result:** 151 wins in 400 games = **37.8%** (95% CI 33.1-42.6%, Wilson).
Equal strength would be 25%.

| Agent | Seats per game | Wins | Win rate per seat |
|---|---|---|---|
| Simple | 1 | 151 | 37.8% |
| Random | 3 | 249 | 20.8% |

- The simple agent's wins by seat (100 games each): 35, 31, 40, 45.
- Average game: 325 turns, 320 moves.
- Against the same opponents, Personal Agent v1 won 23.0 points more (95% CI
  16.3-29.7).

**Supported claim:** the simple heuristic is better than random play, but clearly weaker
than Personal Agent v1.

## Setup and validation for experiments 2 and 3

| Item | Value |
|---|---|
| Games | 400 each, no cutoffs (limit 10,000 turns) |
| Seeds | Experiment 2: 30000-30399. Experiment 3: 40000-40399 |
| Balance | Each of the 16 seat/starting-player combinations played 25 times |
| Rules | `Rules.md`, rules version 1 |
| Code and script | commit `df6cd56`, `evaluate_personal.py` |
| Data | `Results/personal_v1_vs_3simple_400g_seed30000/`, `Results/simple_vs_3random_400g_seed40000/` |

In each experiment, all 400 records are present with the expected seeds, seats and
starting players; 0 illegal choices, 0 forfeited turns; 8 games replayed from their
seeds and matched exactly.

## Methods note (all experiments)

Game *g*'s player-0 agent and game *g+1*'s dice use
the same seed, so neighboring games are not strictly independent. The effect is
expected to be negligible but has not been measured.
