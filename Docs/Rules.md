# Ludo Rules Reference

Updated December 23, 2026 (rules unchanged since November 1). These rules describe our chosen variant. The engine implements the gameplay below. A bounded rule/test coverage review and selected trace-event walkthroughs are complete; full manual play review remains pending. This is not an exhaustive proof of correctness.

- Keep red as shared square 1. Safe squares are `1, 9, 14, 22, 27, 35, 40, 48`. Rotating the numbering by a whole color interval preserves this set.
- Different players may share safe squares without capture.
- Two same-player pieces form a blockade. On unsafe squares, an opposing single piece cannot pass it. On safe squares, other players may pass the blockade, including with single pieces. Own pieces may pass their own blockade.
- A player may split a blockade by moving one piece the full rolled distance. Splitting never grants a free move; odd rolls can move a single piece but not an intact pair.
- Moving the pair requires an even roll: 2 → 1 square, 4 → 2, 6 → 3.
- On shared-track and private home-path squares, at most two pieces of the same player may occupy a square. A single cannot join a friendly pair, and a pair cannot land on a friendly single or pair. Yard and finish are exempt.
- Opposing blockades may share safe squares without capture; the limit is one pair per player there.
- A player must choose a legal move whenever one exists; passing is allowed only when none exists. Splitting is forced only when every available legal move requires it.
- Example: friendly pairs on squares 3 and 4, roll 2. Pair 3 → 4 is illegal; pair 4 → 5 may move intact if otherwise legal. A single piece may instead split from either pair and move two squares if otherwise legal.
- Opposing blockades may pass each other. Capturing an opposing pair requires a moving pair to land exactly on its square; both captured pieces return to the yard. Safe-square protection still applies.
- An intact pair cannot capture an opposing single piece: landing on that single on an unsafe square is illegal. Splitting the pair and moving one piece may capture the single normally.
- Pairs may form and move in the private home path and finish together, using half an even roll and exact finishing.
- The initial engine ends the game immediately when the first player finishes all four pieces. No further moves are allowed. Continuing for second/third/fourth-place rankings is deferred.
- Board numbering does not decide who starts. `run_game()` accepts an explicit starting-player index; experiments rotate lineups and starting seats so every combination is balanced. Human play currently starts with red. Random starting-seat selection is not implemented.

- Roll the full turn sequence before choosing moves: six grants another roll regardless of available moves; stop at the first non-six or third consecutive six. Capturing or finishing grants no additional roll.
- Three consecutive sixes cancel the entire sequence before any pieces move; pass to the next player.
- Otherwise all remaining rolls are visible to the acting player/agent. Use them separately in their original order, choosing a move and recalculating legal choices after each one. A roll with no legal move is consumed without movement. Rolls cannot be reordered or combined.
- A piece that captures may move again with a later roll in the same turn. Some house rules forbid this; we allow it (confirmed December 23).
- A winning move ends the game immediately; discard any unused rolls. Future RL observations must expose the remaining rolls. Benchmark comparisons must account for this information being available.

**Remaining decision:** Final two-player seating; creation currently uses adjacent red/green seats. Current yard release is one piece on a six, not paired release.

**Implemented action handling (agreed October 19):** No legal choices means an automatic pass for that roll, without asking a human/agent or charging a retry. Later stored rolls remain available. An automated agent gets at most three rejected attempts per pending roll; exhaustion forfeits all unused rolls and advances the player once, while preserving earlier valid moves. The game continues. Record rejected attempts and forfeitures; human input may retry until valid or quit. Experiment config records three attempts and the `forfeit_remaining_turn` policy. Game summaries record rejection and forfeiture totals. Unexpected engine/agent programming errors are not treated as invalid choices.

**Implementation boundary:** Mapping, occupancy, safety, counts, shared paths, blockade detection, single-path obstruction, single/pair destinations, landing checks, legal-move generation, applying moves/captures, and winner detection exist. The complete turn loop, random-game runner, and human terminal entry point exist. Agent choices use independent snapshots; summaries are validated on save/load and before aggregation. Persistent transition tracing, automatic checks on sampled games, and selected-event review are implemented. A full manual game review is still pending. Two-player creation currently selects red and green. `has_blockade()` rejects same-owner shared-square stacks larger than two, consistent with the agreed occupancy limit.

**Research implications:** Future RL observations must include pending rolls and actions must support singles and pairs. Player IDs/colors are currently coupled. Rotating starts alone does not balance different agent types across seats, so `game_setup` rotates both. Comparisons with papers require matching rules, information, and evaluation protocols; compatibility is not established by using the name Ludo.
