# Findings

Official, validated results only. Pilots, plans and opinions do not belong here.
An experiment is added only when its data is saved in `Results/`, checked, and tied to
a commit.

| # | Question | Result | Date |
|---|---|---|---|
| 1 | Does Personal Agent v1 beat random play? | Yes: 60.8% wins vs 25% at equal strength | Dec 16, 2026 |
| 2 | Does Personal Agent v1 beat a simple capture-first heuristic? | Yes: 45.5% vs 25% | Dec 16, 2026 |
| 3 | Is the simple heuristic better than random? | Yes: 37.8% vs 25% | Dec 16, 2026 |
| 4 | Is Hunter a stronger opponent than Simple, measured against random? | Yes: 55.8% vs 37.8% | Dec 19, 2026 |
| 5 | Is Guardian a stronger opponent than Simple, measured against random? | Yes: 52.0% vs 37.8% | Dec 19, 2026 |
| 6 | Does Personal Agent v2 improve on v1 against random? | Not shown: 65.0% vs 60.8% | Dec 19, 2026 |
| 7 | Does Personal Agent v2 improve on v1 against simple? | Yes: 53.5% vs 45.5% | Dec 19, 2026 |
| 8 | Does Personal Agent v2 beat three Hunters? | Yes: 36.0% vs 25% | Dec 19, 2026 |
| 9 | Does Personal Agent v2 beat three Guardians? | No advantage found: 25.0% vs 25% | Dec 19, 2026 |
| 10 | Who wins when v2, Hunter, Guardian and Simple share a table? | v2: 38.8%; next is Hunter, 24.5% | Dec 19, 2026 |

**Together:** every heuristic beats random play. Personal Agent v1's hand-designed rules
add strength beyond "capture if possible, otherwise move the front piece", and v2's
front-piece change improves its result against Simple. v2 wins a mixed table clearly but has
no advantage over three Guardians, so an agent's win rate depends on who it plays.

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
| Game, agent and experiment code | commit `45c35e4` |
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
| Code and script | commit `32564a5`, `evaluate_personal.py` |
| Data | `Results/personal_v1_vs_3simple_400g_seed30000/`, `Results/simple_vs_3random_400g_seed40000/` |

In each experiment, all 400 records are present with the expected seeds, seats and
starting players; 0 illegal choices, 0 forfeited turns; 8 games replayed from their
seeds and matched exactly.

## Experiments 4 and 5: Hunter and Guardian vs three random agents

**Question:** Are the two new training opponents stronger than `SimpleAgent`, measured
against the same random opponents?

- **Hunter:** capture, else release a piece, else land 1-6 squares behind the most
  capturable enemies, else move the front piece.
- **Guardian:** save a piece in danger, else release a piece, else move to shelter (home
  lane, safe square or own piece), else move the front piece. Never looks for captures.

**Expected, from unofficial tests on other seeds (committed before the run):** Hunter 56%,
Guardian 53%.

| Agent | Wins in 400 | Win rate | 95% CI (Wilson) | Difference from Simple's 37.8% (95% CI) |
|---|---|---|---|---|
| Hunter | 223 | **55.8%** | 50.9-60.5% | +18.0 points (11.2 to 24.8) |
| Guardian | 208 | **52.0%** | 47.1-56.9% | +14.3 points (7.4 to 21.1) |

- Wins by seat (100 games each): Hunter 54, 58, 55, 56; Guardian 43, 50, 54, 61.
- Average game: Hunter 373 turns, 374 moves; Guardian 313 turns, 319 moves.

**Supported claim:** Hunter and Guardian each do clearly better than Simple against random
opponents.

**Not shown:** which of the two is stronger (their intervals overlap and they were not
tested against each other), or how they do against better opponents.

## Experiments 6 and 7: Personal Agent v2

**Question:** Does advancing the front piece instead of the last piece improve the
personal agent? v2 differs from v1 only in that choice among safe moves.

**Expected, from unofficial tests on other seeds (committed before the run):** 67% vs
random, 58% vs simple.

| Opponents | Wins in 400 | v2 win rate | 95% CI (Wilson) | v1 | Difference (95% CI) |
|---|---|---|---|---|---|
| 3 random | 260 | **65.0%** | 60.2-69.5% | 60.8% | +4.2 points (-2.4 to 10.9) |
| 3 simple | 214 | **53.5%** | 48.6-58.3% | 45.5% | +8.0 points (1.1 to 14.9) |

- Wins by seat (100 games each): vs random 67, 67, 61, 65; vs simple 46, 59, 55, 54.
- Average game: vs random 333 turns, 338 moves; vs simple 308 turns, 277 moves.

**Supported claim:** v2 does better than v1 against three simple agents, though the size of
the gain is uncertain.

**Not shown:** an improvement against random opponents (the interval includes zero), or
against any other opponent. v1 and v2 played different seeds, so the comparisons are not
paired.

## Setup and validation for experiments 4 to 7

| Item | Value |
|---|---|
| Games | 400 each, no cutoffs (limit 10,000 turns) |
| Seeds | 4: 110000-110399. 5: 120000-120399. 6: 130000-130399. 7: 140000-140399 |
| Balance | Each of the 16 seat/starting-player combinations played 25 times |
| Rules | `Rules.md`, rules version 1 |
| Code and settings | commit `3646c93`, `evaluate_personal.py` |
| Data | `Results/hunter_vs_3random_400g_seed110000/`, `Results/guardian_vs_3random_400g_seed120000/`, `Results/personal_v2_vs_3random_400g_seed130000/`, `Results/personal_v2_vs_3simple_400g_seed140000/` |

The four experiments ran at the same time in separate processes, using the settings listed
in `evaluate_personal.py`. In each, all 400 records are present with the expected seeds,
seats and starting players; 0 illegal choices, 0 forfeited turns; 8 games replayed from
their seeds and matched exactly.

## Experiments 8 and 9: Personal Agent v2 vs three Hunters and three Guardians

**Question:** Is v2 stronger than the two strongest training opponents?

**Expected, from unofficial tests on other seeds (committed before the run):** 40% vs
Hunters, 27% vs Guardians.

| Opponents | v2 wins in 400 | v2 win rate | 95% CI (Wilson) | Opponent win rate per seat |
|---|---|---|---|---|
| 3 Hunters | 144 | **36.0%** | 31.4-40.8% | 21.3% |
| 3 Guardians | 100 | **25.0%** | 21.0-29.5% | 25.0% |

- v2 wins by seat (100 games each): vs Hunters 42, 34, 35, 33; vs Guardians 27, 23, 23, 27.
- Average game: vs Hunters 471 turns, 474 moves; vs Guardians 297 turns, 305 moves.
- In the Hunter games, all agents' wins by seat were 121, 106, 97, 76 (about 100 each
  expected). This may be chance and was not investigated. v2 held every seat equally often.

**Supported claim:** v2 is stronger than Hunter at a table of three Hunters. No advantage
over three Guardians was found.

**Not shown:** that v2 and Guardian are exactly equal (the interval allows a few points
either way), or why Guardian holds v2 level.

## Experiment 10: Personal Agent v2, Hunter, Guardian and Simple together

**Question:** Which agent wins most when all four play each other?

**Expected:** none recorded; this table had not been tested before.

| Agent | Wins in 400 | Win rate | 95% CI (Wilson) |
|---|---|---|---|
| Personal Agent v2 | 155 | **38.8%** | 34.1-43.6% |
| Hunter | 98 | 24.5% | 20.5-28.9% |
| Guardian | 84 | 21.0% | 17.3-25.3% |
| Simple | 63 | 15.8% | 12.5-19.6% |

- v2 won more than Hunter by 14.3 points (95% CI 6.6 to 21.9), Guardian by 17.8 (10.4 to
  25.1) and Simple by 23.0 (16.1 to 29.9). Hunter won 8.8 more than Simple (2.6 to 14.9).
- Not separated: Hunter and Guardian (3.5, -3.1 to 10.1); Guardian and Simple (5.2, -0.7 to
  11.2).
- Average game: 344 turns, 337 moves.

**Supported claim:** v2 is the strongest agent at this mixed table.

**Not shown:** the same ranking at other tables. Against three Guardians (experiment 9) v2
had no advantage.

**Limit:** every agent held every seat and start equally often, but the turn order was
always v2, Hunter, Guardian, Simple. Effects of who sits next to whom were not tested.

## Setup and validation for experiments 8 to 10

| Item | Value |
|---|---|
| Games | 400 each, no cutoffs (limit 10,000 turns) |
| Seeds | 8: 150000-150399. 9: 160000-160399. 10: 170000-170399 |
| Balance | Each of the 16 seat/starting-player combinations played 25 times |
| Rules | `Rules.md`, rules version 1 |
| Code and settings | commit `e124c07`, `evaluate_personal.py` |
| Data | `Results/personal_v2_vs_3hunter_400g_seed150000/`, `Results/personal_v2_vs_3guardian_400g_seed160000/`, `Results/v2_hunter_guardian_simple_400g_seed170000/` |

The three experiments ran at the same time in separate processes, using the settings listed
in `evaluate_personal.py`. In each, all 400 records are present with the expected seeds,
seats and starting players; 0 illegal choices, 0 forfeited turns; 8 games replayed from
their seeds and matched exactly.

## Methods note (all experiments)

Game *g*'s player-0 agent and game *g+1*'s dice use
the same seed, so neighboring games are not strictly independent. The effect is
expected to be negligible but has not been measured.
