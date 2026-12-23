# Working on the Ludo research engine

## Purpose
This is a solo senior CS research project. Build a trustworthy, reproducible Ludo simulator, then random/heuristic agents, then an RL interface and PPO experiments. The student needs to understand the implementation.

The provisional research question concerns how training opponents (fixed heuristics versus self-play) and rewards (sparse versus shaped) affect learning speed, unfamiliar-opponent performance, and behavior in four-player Ludo. Two-player games may be a pilot. Novelty and paper/benchmark compatibility require verification; do not present them as established.

## Working style
- Explain the purpose, syntax, and one concrete Ludo example before new implementation. Keep explanations brief and beginner-friendly.
- The student normally writes the code. Review their work, fix errors in the requested portion, run relevant checks, and explain corrections. Do not implement future tasks unless asked.
- Group new tasks into small connected sections. As requested November 16, explain assignments in chat and log completed work in `Docs/Infrastructure_Progress.md` afterward; do not pre-log new tasks. Understanding takes priority over deadlines; introduce RL one concept at a time, with theory before implementation.
- Mark tasks complete only after checking the code and tests. After roughly 8–10 additional completed tasks, condense their descriptions into short progress rows.
- Preserve the student's edits. Resolve routine coding details independently; ask about unresolved game rules before implementing behavior that depends on them.

## Continuing from a fresh chat
- Read `Docs/Infrastructure_Progress.md` for the current task and inspect the relevant code before claiming what is implemented. Files may have changed since the last progress entry.
- Consult `Docs/Rules.md` for this project's Ludo variant and unresolved decisions; do not substitute generic Ludo rules.
- Consult `Docs/Research_Progress.md` for research discussions and `Docs/Project_Map.md` for teaching explanations when relevant. Verify paper-specific claims against the papers.
- Keep current status in the progress file rather than duplicating it here. Update affected documentation briefly when behavior changes.

## Design boundaries
- Relative position is a piece's progress; absolute position is a shared-track square. Player IDs are not list indexes.
- Keep game rules separate from rewards and agent decisions. Legal-move generation must not mutate state; applying a move is a separate operation.
- Keep randomness seedable. Test agreed rules, including safe squares, pair movement, captures, and exact finishing.
- Build and verify complete random-agent games before connecting PPO. Do not generate the entire planned project at once.

## Checks
Run commands from this directory:
- `python3 Check.py` — only a short, readable demonstration of the current task. Do not make this run the full suite or print lengthy output.
- `python3 -m unittest discover -s Tests -q` — all regression checks, including foundations moved from `Check.py`. Do not use `python3 -m unittest Check` as the full suite.

Keep regression tests separate from the short demonstration. Test relevant edge cases and confirm failed actions leave state unchanged. Report results concisely; distinguish tested components from the unfinished engine.

## Where things go
- The top level holds only `README.md`, this file, and scripts you run. Documents go in `Docs/`; superseded ones in `Docs/Archive/`.
- `Docs/Findings.md` holds official, validated results only: saved data, checked, tied to a commit. No pilots or plans.
- Official experiments are entries in `EXPERIMENTS` in `evaluate_personal.py`. Never change a finished one; use a new seed and folder. Commit code and the prediction before running, and do not edit game, agent or experiment code mid-run.
- Never overwrite anything in `Results/` or `Review_Evidence/`.

## Current handoff

Updated December 23, 2026. The simulator has six selectable agent configurations, 149 passing tests and ten official 400-game baseline experiments. See [Docs/Findings.md](Docs/Findings.md). MixedAgent was retired. Freeze heuristic development and defer ablations.

- RL pages 1-4 are done: the RL loop (theory only), `RL/actions.py`, `RL/observations.py` and `RL/rewards.py`.
- Page 5, `RL/ludo_env.py`, is in progress and uncommitted. `reset` sets up a game. Next the student writes `play_until_learner`, then `step` and `action_masks`. It is plain Python for now; no third-party library is installed.
- Rule confirmed December 23: a capturing piece may move again with a later roll in the same turn. Do not change it.
- Proposed roles are Random for the pilot, Simple/Hunter/Guardian for fixed-opponent training, and Personal v1/v2 for held-out evaluation. Keep both Personal versions out of training and tuning. Self-play will use policy snapshots.
- Before official PPO trials, address seed reuse across games and confirm the experiment design with the advisor. RL training has not started.
- Full manual play review and an import test for `human_play.py` remain pending. Avoid claims of exhaustive correctness.
