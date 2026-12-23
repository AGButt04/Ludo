# Infrastructure Progress

Updated December 23, 2026. Log of completed, verified work. Validated research results are in [Findings.md](Findings.md), not here.

## Current status

- The engine plays complete two- and four-player games under [Rules.md](Rules.md), with seeded dice, optional traces and agent isolation.
- Six agent types can sit in any seat: `"random"`, `"simple"`, `"hunter"`, `"guardian"`, `"personal"` and `"personal_v2"` ([personal agent design](Personal_Agent_Design.md)).
- Experiments resume safely, rotate seats and starting players fairly, and count wins by agent type.
- 149 tests pass. The sampled audit matches an independent reference on 18,130 legal-choice sets. This is evidence, not exhaustive correctness.
- Pending: a full manual play review and an import test for `human_play.py`.
- RL actions, observations and sparse rewards are done. The environment is in progress; no training has started.

Run commands are in the [README](../README.md).

## Completed implementation tasks

| Task | Purpose |
|---|---|
| 1. Board constants | Define track, yard, home path, and finish positions. |
| 2. Piece | Store owner, piece ID, and progress. |
| 3. Player | Assign a color and create four independent pieces. |
| 4. GameState | Store players, current turn, and rolls. |
| 5. Fresh match | Create independent two-/four-player games. |
| 6. Seeded dice | Produce reproducible rolls. |
| 7. Candidate destination | Calculate release, movement, and exact finishing. |
| 8. Shared-board mapping | Convert relative progress to absolute squares. |
| 9. Square occupancy | Find pieces on a shared square. |
| 10. Rule discussion | Document the agreed variant; remaining decisions stay in Rules.md. |
| 11. Safe squares | Identify capture-protected squares. |
| 12. Piece counts | Count one player's pieces at a shared square. |
| 13. Move | Represent selecting one piece or a pair. |
| 14. Shared path | Find shared squares crossed by a move. |
| 15. Blockade detection | Identify same-player pairs. |
| 16. Path obstruction | Block singles at opposing unsafe blockades. |
| 17. Legal choices | Combine destinations, path checks, and landing rules. |
| 18. Apply moves and detect wins | Move pieces, capture opponents, and recognize a winner. |
| 19. Turn progression | Collect rolls, cancel three sixes, consume choices, and advance players. |
| 20. Random-agent games | Run complete seeded games with a turn limit. |
| 22. GameResult | Store outcome, settings, turns, moves, and cutoff status. |
| 23. Return game summaries | Populate GameResult from the runner. |
| 24. Result file I/O | Append and reload game summaries as JSON Lines. |
| 25. Batch games and statistics | Vary seeds, rotate starting seats, save games, and summarize results. |
| 26. Run identity/config | Reuse compatible settings; reject incompatible/orphaned results. |
| 27. Resume experiments | Fill missing games without duplicates; rotate starting seats. |
| 28. Invalid-action recovery | Retry choices; forfeit remaining turn after three rejections; count failures. |
| 30. Agent isolation | Pass fresh deep copies of state and legal choices on each attempt. |
| 31. Result validation | Check field types, ranges, outcomes, and counter bounds before save/load/summary. |
| 32. Documentation | Updated map, walkthrough, rules/status, and run commands. |

## Task 21 — Gameplay audit

**Status:** Trace implementation and bounded automated/selected-event review complete. Full manual review remains open; do not describe the entire game as manually inspected.

`Game/audit.py` provides snapshots, action records, and JSONL saving. `run_game(trace=records)` collects events without changing sampled results. `Results/audit_seed_0.jsonl` preserves the reviewed game. The trace is diagnostic evidence, not PPO experience data or a proof of legal-choice completeness.

## Task 29 — Human terminal play

**Status:** Implemented. Numbered choices, input retries, quit/end-of-input, random opponents, passes, and compact move/capture reports work in focused checks. Student plans to play a full game; persistent interface tests remain pending.

## Task 33 — Personal agent: identify immediate wins

**Status:** Complete for these two helpers. `simulate_move()` and `winning_moves()` verified for single/pair wins, non-winning finishes, empty choices, and unchanged input state/choices. All 76 tests pass. Move selection and runner integration are not implemented yet. **File:** `Agents/AGB.py`.
**Purpose:** Implement Rule 1 of `Personal_Agent_Design.md`: recognize a move that wins the whole game, without changing the real board.

1. Create `PersonalAgent`. Add `simulate_move(self, state, move) -> GameState`: deep-copy the state, call `play_turn(copy, move)`, and return the copy. Inputs are a state with a pending roll and a legal move.
2. Add `winning_moves(self, state, moves) -> list[Move]`: remember the current player's ID, simulate each supplied legal move on a fresh copy, and collect moves for which `has_won(copy, player_id)` is true. Return `[]` if none wins.

**Example:** Positions `[57, 57, 57, 56]`, roll 1: moving piece 3 wins. Finishing one piece while others remain outside does not count as winning.
**Checks after review:** Single-piece win, pair finish that wins, non-winning finish, empty choices, and original state/rolls unchanged. No runner integration or fallback priorities yet; known-roll planning comes later. Build the full design gradually and document conflicts when resolved.

## Task 34 — Personal agent: detect single-roll capture threats

**Status:** Complete. Verified single/pair captures, splitting a pair, later opponents, blocked routes, protected positions, ended games, and unchanged inputs. All 78 tests pass. **File:** `Agents/AGB.py`.
**Purpose:** Support Rule 2 by identifying possible captures, without choosing a defensive move yet.
1. Add `capture_threats(self, state, player_id, piece_id) -> list[tuple[int, int]]`. Resolve the target by IDs using existing lookup helpers. Yard, private-home, finished, and safe-square pieces return `[]`.
2. On copies, consider each other player acting with each roll 1–6. Set their current-player index, replace the pending roll, clear remaining rolls, and generate legal choices. Simulate choices; if the target is captured, record `(opponent_id, roll)` once for that roll.
3. Test singles/pairs, unsafe blockades, safe/private squares, and unchanged inputs. Return no threats for an ended game. This is a hypothetical single-roll test on the supplied board, not a forecast of intervening moves, extra rolls, or opponent preferences. Known-roll plans will evaluate threats after our own sequence.

**Example:** Red at relative 16 and Green at relative 1: Green can capture Red with a 2, so include `(1, 2)` if that move is legal. This is possible capture, not a probability estimate.

## Task 35 — Personal agent: list threatened pieces

**Status:** Complete. Ordering, current-player ownership, empty results, and unchanged state verified; all 79 tests pass. **File:** `Agents/AGB.py`.
**Purpose:** Give Rule 2 the current player's threatened pieces, most advanced first; defensive move selection follows later.
1. Add `threatened_pieces(self, state)`: loop through `state.current_player().pieces` and collect pieces whose `capture_threats(state, player.player_id, piece.piece_id)` is nonempty.
2. Sort the collected list by `piece.position`, descending, and return it. Do not change positions or sort the player's original list.
**Checks:** Empty result when safe; multiple threatened pieces ordered by progress; only current player's pieces; original state unchanged. Equal progress does not yet decide which defensive move to choose.

## Task 36 — Personal agent: find protective moves

**Status:** Complete for immediate-move protection. Verified advanced-piece preference, fallback to a savable piece, indirect protection, no-saving/no-threat cases, and unchanged inputs. All 80 tests pass. Full known-roll planning and agent move selection remain pending. **File:** `Agents/AGB.py`.
**Purpose:** Rule 2's immediate-move helper: return legal choices that remove all threats to the most advanced savable piece.
1. Add `protective_moves(self, state, moves)`. Visit `threatened_pieces(state)` in its existing order.
2. For each threatened piece, simulate every supplied legal move independently. Collect moves for which that piece has no capture threats afterward (look it up using its original IDs).
3. Return the collected moves for the first savable piece; otherwise continue to the next piece. Return `[]` if none can be saved. A move may save a piece indirectly, such as capturing its attacker; do not restrict to moves selecting that piece.
**Checks:** Advanced savable piece preferred; unsavable advanced piece skipped; no protection returns empty; indirect protection; state unchanged. Return all qualifying moves without inventing a tie-break. Full stored-roll planning remains Rule 9; this helper alone does not complete the full agent.

## Task 37 — Personal agent: identify deployment moves

**Status:** Complete. Legal releases, non-six, full starting square, no yard pieces, empty choices, and unchanged inputs verified. All 81 tests pass. **File:** `Agents/AGB.py`.
**Purpose:** Support Rule 3 by identifying legal choices that release a piece from the yard.
1. Add `deployment_moves(self, state, moves)`. Inputs are the current state and its supplied legal moves.
2. For each move, use `get_move_pieces(state, move)` to find its selected pieces. If it selects one piece currently at `YARD`, collect the move.
3. Return the collected moves. No simulation or repeated dice validation is needed because the choices are already legal.
**Checks:** Six with yard pieces, non-six, blocked/full starting square, no yard pieces, empty choices, unchanged inputs. Choosing deployment versus protection and the exact progress threshold remain separate decisions.

## Task 38 — Personal agent: deployment versus protection

**Status:** Complete for this immediate-move conflict. Threshold filtering, deployment preference below halfway, advanced protection, unsavable advanced piece, unavailable deployment, empty choices, and unchanged inputs verified. All 83 tests pass. Rule 3's urgency exception and other rule conflicts remain pending. **File:** `Agents/AGB.py`.
**Purpose:** Apply the agreed halfway boundary to this specific Rule 3 conflict.
1. Give `protective_moves` an optional `minimum_position=TRACK_START`. Skip threatened pieces below that position before simulating saving moves. Existing calls keep their behavior.
2. Add `deployment_or_protection(self, state, moves)`. Find deployment moves. If available, return protective moves for positions 27+ when any exist; otherwise return deployment moves. If deployment is unavailable, return ordinary protective moves.
**Checks:** Threshold filtering, unsavable advanced piece, deployment unavailable, neither option, unchanged inputs, existing Rule 2 tests. Boundary agreed November 16: `(position - 1) / 51`, so 26 is below halfway and 27 above. Immediate wins remain higher priority in later integration; capture conflicts, urgency, ties, and full-turn planning remain separate.

## Task 39 — Personal agent: identify captured pieces

**Status:** Complete. `captured_pieces(state, move)` returns opponents' original pieces that go from outside the yard to the yard in a simulated move. Single/pair captures, safe-square coexistence, existing yard pieces, original progress, and unchanged state verified. All 84 tests pass. Capture preferences remain pending.

## Task 40 — Personal agent: list capturing moves

**Status:** Complete. `capture_moves(state, moves)` filters supplied legal choices using `captured_pieces`. Mixed capturing/noncapturing choices, no captures, empty input, and unchanged inputs verified. All 85 tests pass. Ranking captures remains undecided.

## Task 41 — Personal agent: detect immediate winning threats

**Status:** Complete for detection. `immediate_winning_threats(state)` reports opponent/roll pairs with a legal one-move win, excluding the current player. Single/pair finishes, multiple opponents, non-winning states, ended games, and unchanged inputs verified. All 86 tests pass. Choosing preventive moves remains pending; comparisons after simulation must retain the original agent's perspective when the turn advances.

## Task 42 — Personal agent: prevent immediate winning threats

**Status:** Complete for removing all single-roll winning threats. `win_preventing_moves` simulates legal choices and checks opponents from the original player's perspective using the optional `player_id` argument. Capture prevention, unpreventable private-lane threats, multiple threats, no emergency, empty choices, turn advancement, and unchanged inputs verified. All 88 tests pass. Partial intervention and final choice integration remain pending; an empty list does not mean the game is already lost.

## Task 43 — Personal agent: identify safe captures

**Status:** Complete. `safe_capture_moves` keeps captures only when every moved piece is unthreatened afterward under the single-roll model. Safe/exposed single and pair captures, no duplicate pair entry, noncapturing/empty choices, and unchanged state verified. All 89 tests pass. Pair preference within safe captures remains next.

## Task 44 — Personal agent: prefer safe pair captures

**Status:** Complete. `preferred_capture_moves` returns safe pair captures when available, otherwise safe single captures. Safe pair versus advanced single, exposed pair versus safe single, empty/no-capture choices, and unchanged inputs verified. All 90 tests pass. Comparing captures against other strategic options and ranking captures within the same category remain unresolved.

## Task 45 — Personal agent: rank safe captures by opponent progress

**Status:** Complete. Within the preferred capture category (safe pairs before safe singles), `preferred_capture_moves` keeps moves capturing the most advanced opponents, preserving ties. Advanced singles/pairs, unsafe advanced capture fallback, no duplicate pair entries, and unchanged inputs verified. All 91 tests pass. Cross-rule priorities and final move selection remain pending.

## Task 46 — Personal agent: identify home-entry moves

**Status:** Complete. `home_entry_moves` identifies shared-track to private-home/finish transitions. Single/pair entry, exact boundary, direct finish, already-home moves, ordinary track moves, releases, empty choices, and unchanged inputs verified. Fixed missing constant imports and an extra colon in the condition. All 92 tests pass. Comparing entry with other preferences remains pending.

## Task 47 — Personal agent: capture versus home entry

**Status:** Complete for this immediate-move comparison. Threatened home-entry choices take priority; otherwise use ranked safe captures, then home entry. Any safe capture qualifies regardless of opponent progress (November 23 decision). Fixed the saved `move`/`moves` typo. Rescue priority, capture ranking, low-progress captures, unsafe capture fallback, missing options, and unchanged inputs verified. All 93 tests pass. Final rule integration and full-turn planning remain pending.

## Task 48 — Personal agent: flag exposed safe-square departures

**Status:** Complete. `exposed_safe_square_moves` flags legal moves whose selected pieces start on a shared safe square and become threatened afterward. Single/pair exposure, safe departure, color mapping, unsafe origins, home entry, yard/private-lane moves, empty choices, and unchanged inputs verified. All 94 tests pass. Choosing useful safe alternatives and known-roll planning remain pending.

## Task 49 — Personal agent: share moved-piece safety checks

**Status:** Complete. `safe_moves` checks any supplied legal choice; `safe_capture_moves` filters captures then delegates to it. Existing capture tests and new ordinary-move, home-lane, deployment, empty-input, and state-preservation checks pass. All 95 tests pass. Safety means selected pieces are unthreatened after this move under the single-roll model; other pieces and full-turn planning are separate.

## Task 50 — Reuse shared-square occupancy during legal-move generation

**Status:** Complete; public-input validation regression corrected. `occupancy(state)` is computed once in `legal_moves` and passed through path/landing helpers. Claude reported random games 90→46 ms, all sampled agent helpers 57→27 ms, 345,018 old/new legal-choice comparisons, and the 64-game/18,130-choice audit passing. Those measurements were not rerun by Codex. Codex found that replacing `pieces_at` removed square validation from `count_pieces_at`/`has_blockade`; restored `validate_square(square)` and added a regression test for invalid ranges/types with and without supplied occupancy. All 96 tests pass after the fix. Rebuild occupancy after state changes; it is not a persistent cache.

## Task 51 — Personal agent: prefer safe alternatives to exposed departures

**Status:** Complete for Rule 6's immediate-move preference. `safe_square_departure` detects exposed safe-square departures, excludes them from alternatives, and reuses `safe_moves` to return alternatives whose moved pieces remain unthreatened. Existing tests cover safe alternatives, only exposed choices, unexposed departures, unsafe origins, pair/split exposure, threatened alternatives, empty input, and unchanged inputs. All 97 tests pass (November 29 review). `[]` means this preference offers no candidates, not permission to pass: future `choose_move` must retain the original legal choices for fallback. Full known-roll planning remains Rule 9; this helper does not assess broader strategic usefulness or the safety of unmoved pieces. No agent code changed during this review.

## Task 52 — Name the agent's halfway threshold

**Status:** Complete. Claude replaced the Rule 3 literal with module-level `HALFWAY = 27` in `Agents/AGB.py`; `deployment_or_protection` passes it to `protective_moves`. Codex verified the value, usage, and both existing threshold/deployment test methods. Behavior is unchanged: 27 is the first relative position above halfway. Board start/safe-square values of 27 remain separate gameplay constants.

## Tasks 53–55 — Personal agent: unsafe-square blockade preferences

**Status:** Complete for Rule 7's immediate-move helpers (November 30 review). `friend_on_unsafe_square`, `pair_splitting_moves`, and `pair_forming_moves` detect unsafe shared-square pairs. `holds_back_opponent` checks opponent singles 1–6 route steps behind; `blockade_preference` favors useful non-splitting formations, then keeping existing unsafe pairs. Fixed a review finding: opponent pairs were incorrectly counted as singles; added regression cases reproducing the error before fixing it. All 101 tests pass, including formation/splitting, safe/private exclusions, route/home boundaries, forced splitting, and unchanged inputs. Rule 7 decisions recorded in `Personal_Agent_Design.md`. Empty output means no preference, not pass. Whole-turn planning, higher-priority interactions, and `choose_move` remain pending.

## Task 56 — Personal agent: ordinary advancement preferences

**Status:** Complete for Rule 8's immediate-move helpers (December 3 review). `trailing_piece_moves` returns safe moves of the least-progressed selected shared-track piece, preserving ties. `threatened_advancement` returns moves of the most-progressed piece only when every supplied choice moves a currently threatened piece that remains threatened. Reviewed tests cover ordering, safety, ties/singles/pairs, yard/private-lane exclusions, home entry, other colors, empty choices, and unchanged inputs. All 103 tests pass; no code changes needed. These are candidate preferences, not a complete policy: `choose_move` must enforce higher priorities and fallback. Threat comparison is binary (present/absent), not a ranking of partial risk reductions; that design question remains open. Full-turn planning remains Rule 9.

## Task 59 — Capture versus deployment with rescue priority

**Status:** Complete for the helper changes (December 12 verification). Extracted `threatened_entry_moves(state, home_moves)` from `capture_or_home_entry` for reuse. Added `capture_or_deployment` (user's option B with option 1's rescue check): when deployment and preferred safe captures both exist, defer with `[]` if threatened home entry or protection of a piece at `HALFWAY` or above is available. Otherwise prefer the ranked captures when their captured position is at least `HALFWAY`; prefer deployment below that threshold. If either category is absent, return no preference for later decision steps. All 104 tests pass; Codex independently reran the suite. No implementation changes made during logging. Final policy integration remains separate.

## Task 60b — Give advanced rescue an explicit policy priority

**Status:** Complete for this integration fix (December 12 verification). `choose_move` now checks `advanced_protection` (wrapper for `protective_moves(..., HALFWAY)`) after own wins and opponent-win prevention, before capture/deployment decisions. Removed the advanced-protection guard from `capture_or_deployment`; its threatened-home-entry guard remains for standalone calls. Codex inspected the order and independently reran all 106 tests; added the home-entry rescue scenario to the existing `choose_move` test alongside advanced-piece rescue over capture. Both choose piece 1 as intended. In the integrated policy the home-entry example is handled by `advanced_protection`, not a later numbered step; `[]` in the standalone helper merely defers. Seeded ties and legal fallback remain. No agent implementation changes made during this review; runner integration/evaluation and postponed Rules 9–10 are separate work. This supersedes Task 59's advanced-rescue deferral description.

## Task 61, Part C1 — Balance agent seats and starting seats

**Status:** Complete for the setup helper. `game_setup(game_id, lineup)` in `Experiments/batch.py` rotates the lineup by `game_id % n` and sets the starting seat to `(game_id // n) % n`, returning a new lineup without changing the input. With one personal agent, every agent-seat/starting-seat combination appears once per 16 games for four players (four games for two players), then repeats. `test_game_setup_rotates_agents_and_starts` verifies examples, cycle repetition, combination coverage, two-player ordering, and unchanged input. Codex independently reran all 109 tests: pass. Connecting this helper to experiment execution and saved-run compatibility is separate from C1.

## Task 61, Parts C2-C3 — Record and summarize agent lineups

**Status:** Complete (December 13, `0973a78`). `GameResult.agent_types` stores the agent type in each seat and is validated. Run configs use schema version 3 with `agent_lineup`; `run_experiment(lineup=...)` uses `game_setup` and rejects a different lineup on resume. Summaries add `wins_by_agent` and `win_rates_by_agent_seat`. 117 tests passed.

## Task 62 — Simple heuristic opponent

**Status:** Complete (December 16, `32564a5`). `SimpleAgent` captures if any move captures, safe or not; otherwise it moves the most advanced movable piece. Ties are broken with its seeded generator. A win-first rule was left out: a check of all Red positions and rolls found that whenever a winning move exists it is the only legal move. Registered as `"simple"` in `make_agent`. Seven new tests; 124 pass.

## Task 63 — Official evaluation

**Status:** Complete (December 16, `0033a17` and `2999cf0`). `evaluate_personal.py` runs a list of official 400-game experiments and reprints finished ones. Results are in [Findings.md](Findings.md).

## Project cleanup

**Status:** Complete (December 16). Documents moved to `Docs/`; the November 1 code walkthrough was archived because `Project_Map.md` replaced it. References, README and AGENTS.md updated. No game, agent or experiment code changed.

## Mixed agent — tried and removed

**Status:** Removed December 17. `MixedAgent` (Simple plus one defense rule) was built and evaluated at `5aa5d5c`, then dropped: the rule changed only 22 of 25,714 decisions against Simple, so it was not a distinct opponent. Hunter and Guardian replaced it.

## Personal Agent v2, Hunter and Guardian

**Status:** Complete (December 18-19). `PersonalAgent(advance="front")` is registered as `"personal_v2"` (`d2885d7`); v1 is unchanged. `HunterAgent` (`69c9228`) and `GuardianAgent` (`0661e0f`) are registered as `"hunter"` and `"guardian"`. Rules used by more than one agent live in `Agents/helpers.py` (`8da2bb0`). 141 tests pass. Official results for experiments 4-10 are in [Findings.md](Findings.md).

## RL pages 2-4: actions, observations and rewards

**Status:** Complete (December 20-21, `342cdf0`). `RL/actions.py` gives the four single and six pair choices fixed IDs 0-9, converts between IDs and `Move`s, and builds a legal-action mask from `legal_moves`. `RL/observations.py` encodes the board as 19 numbers from 0 to 1: the learner's pieces first, then the other players in turn order, the current roll and up to two waiting rolls. `RL/rewards.py` returns 1 for a win, -1 for a loss and 0 otherwise. Masks matched the legal moves in all 34,632 decisions of 100 random games. Eight new tests; 149 pass.

## Workflow

Explain → student implements → review/fix → test. Keep chunks understandable, preserve the student's code ownership, and avoid repeating demo edits or adding speculative infrastructure. The user authorized this cleanup; useful tests and existing results are retained.

November 16 preference: explain new tasks in chat; log completed work here afterward. Understanding takes priority over presentation deadlines.
