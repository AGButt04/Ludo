# Ludo RL

A senior CS research project: a reproducible Ludo simulator, hand-designed agents, and
(in progress) reinforcement learning experiments.

## Research goal

Investigate how training opponents and reward design affect four-player PPO agents'
learning speed, performance against unfamiliar opponents, and behavior. The question is
provisional; novelty and paper compatibility still need verification.

## Results so far

Win rate of one agent against three opponents, 400 games each (25% = equal strength):

| Agent | Opponents | Win rate | 95% CI |
|---|---|---|---|
| Personal Agent v1 | Random | 60.8% | 56-65% |
| Personal Agent v1 | Simple heuristic | 45.5% | 41-50% |
| Personal Agent v2 | Random | 65.0% | 60-70% |
| Personal Agent v2 | Simple heuristic | 53.5% | 49-58% |
| Personal Agent v2 | Hunter | 36.0% | 31-41% |
| Personal Agent v2 | Guardian | 25.0% | 21-30% |
| Hunter | Random | 55.8% | 51-61% |
| Guardian | Random | 52.0% | 47-57% |
| Simple heuristic | Random | 37.8% | 33-43% |

With all four at one table (400 games): Personal Agent v2 38.8%, Hunter 24.5%, Guardian
21.0%, Simple 15.8%.

Details, limits and validation: [Docs/Findings.md](Docs/Findings.md).

## Run

Python standard library only; tested with Python 3.13. From this folder:

```bash
python3 human_play.py                         # Play as Red against three random agents
python3 run_game.py                           # One game with four random agents
python3 evaluate_personal.py                  # Official experiments (finished ones just reprint)
python3 Check.py                              # Short capture demo
python3 -m unittest discover -s Tests -q      # All tests
```

## Folders

| Folder | Contents |
|---|---|
| `Game/` | The referee: board, rules, dice, engine, traces |
| `Agents/` | `random_agent.py`, `simple_agent.py`, `hunter_agent.py`, `guardian_agent.py`, `AGB.py` (Personal Agent v1 and v2), `helpers.py` (shared rules) |
| `RL/` | Action IDs and legal-move masks, observations, sparse rewards |
| `Experiments/` | Running, saving, resuming and summarizing many games |
| `Tests/` | Regression tests and the sampled legal-move audit |
| `Results/` | Saved games. Never overwrite |
| `Review_Evidence/` | Saved audit reports. Never overwrite |
| `Docs/` | All project documents |

## Documents

| Document | Read it for |
|---|---|
| [Findings](Docs/Findings.md) | Official, validated results only |
| [Project_Map](Docs/Project_Map.md) | How the code fits together, step by step |
| [Rules](Docs/Rules.md) | The exact Ludo variant used here |
| [Personal_Agent_Design](Docs/Personal_Agent_Design.md) | The strategy behind Personal Agent v1 |
| [Research_Progress](Docs/Research_Progress.md) | Literature, research question, experiment design |
| [Infrastructure_Progress](Docs/Infrastructure_Progress.md) | Log of completed tasks |
| [Archive](Docs/Archive/) | Old documents kept for history |

In progress: the RL environment. Not built yet: PPO training, self-play, and the 2x2 research
experiments.
