# Findings

Official, validated results only. Pilots, plans and opinions do not belong here.
An experiment is added only when its data is saved in `Results/`, checked, and tied to
a commit.

| # | Question | Result | Date |
|---|---|---|---|
| 1 | Does Personal Agent v1 beat random play? | Yes: 60.8% wins vs 25% at equal strength | Dec 16, 2026 |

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

**Note for the methods section:** game *g*'s player-0 agent and game *g+1*'s dice use
the same seed, so neighboring games are not strictly independent. The effect is
expected to be negligible but has not been measured.
