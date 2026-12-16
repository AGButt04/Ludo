# Abdul's rule-based Ludo agent

Updated December 16, 2026. Playing preferences; implementation status is tracked in Infrastructure_Progress.md.
Goal: imitate Abdul's defensive, progress-focused style in a winner-only game.
Strength must be tested; these are personal heuristics, not proven optimal rules.
Use Rules.md for game mechanics. Discuss implementation separately, step by step.

## Essential concepts

- **Progress:** Distance traveled on the shared path toward private-lane entry.
  Above 50% is well progressed; above 75% is very well progressed.
  Agreed November 16: measure `(position - 1) / (52 - 1)` from release to
  private-lane entry. Positions 26 and below are below halfway; 27 and above
  are above halfway. No integer position is exactly halfway.
  Pieces inside the private lane cannot be captured.
- **Threat (initial model):** An opponent could legally capture the piece with
  one roll of 1–6. Check actual legality, not just distance. Extra-roll threats
  and predictions of opponent behavior are outside this initial model.
- **Real protection:** The move removes a threat. Changing the required capture
  roll from 3 to 5 does not improve single-roll odds: both have probability 1/6.
- **Pairs:** Singles cannot capture intact pairs; opposing pairs can. An intact
  pair cannot capture a single. Safe squares still protect pieces.
- **Known rolls:** Consider current and remaining rolls together, in order.
  Do not assume future rolls. No opponent acts between your stored rolls.

## The 10 rule groups

These numbers identify rules, not a complete priority ranking. Winning always
comes first; the other preferences depend on context and the exceptions below.

Agreed November 17: after checking for our own immediate win, check at each
decision for opponents who can win with one legal move on a roll of 1–6,
including pair finishes. Prevent such a win when possible before ordinary
preferences. This is a possible win, not a guaranteed roll or a full-turn forecast.
How to choose between partial interventions against multiple threats remains open.

1. **Win immediately.** Finish the fourth piece whenever possible.

2. **Protect what can actually be saved.** Among pieces whose threats can be
   removed, favor the most progressed. Save a less-progressed piece if moving
   the advanced one would leave it threatened. Escaping single-roll reach with
   an advanced piece can beat reaching a safe square with a less-progressed one.

3. **Deploy versus protect.** Use early sixes to release pieces. When deployment
   conflicts with saving a threatened piece, favor deployment below 50% progress
   and protection above 50%. Redeploy captured pieces promptly when advanced
   pieces do not need saving. Urgent intervention against a near-winner may override.

4. **Capture for useful benefit.** Prefer capture over otherwise comparable safe
   advancement. Any safe capture beats private-lane entry for an unthreatened
   piece, with no minimum opponent progress. Saving a threatened home-entry
   piece takes precedence over ordinary captures, regardless of opponent progress.
   Accept risk when necessary to stop a near-winner and preserve a chance of first
   place. Entering the private lane is not itself winning.
   With equally safe capture choices, prefer a pair over a single, even a more
   advanced single: both captured pieces must redeploy. Preventing an immediate
   opponent win takes precedence over capturing a different opponent's pair.
   A safe single capture beats an exposed pair capture. Here a safe capture
   means none of our moved pieces has a single-roll capture threat afterward;
   this does not certify safety for all our other pieces or across a full turn.
   Within safe pair captures, or safe singles when no safe pair capture exists,
   prefer the opponent's highest relative position. Keep tied choices for later
   tie-breaking. Unsafe advanced captures are excluded before ranking progress.

5. **Secure private-lane entry.** Prefer entry over ordinary safe advancement or
   grouping, unless protection or a safe capture takes priority. Do not keep
   pieces outside merely to have somewhere to spend rolls.

6. **Leave shelter carefully.** Keep a piece on a safe square when leaving exposes
   it and another useful safe move exists. Leave when a roll or known sequence
   permits useful progress without immediate exposure. A large roll alone does
   not guarantee safety.

7. **Preserve unsafe-square blockades and form obstructing pairs.** Agreed November
   29–30: within this rule, preserve existing pairs on unsafe shared squares;
   split only when every legal choice splits such a pair. Safe-square/private-lane
   pairs are outside this preservation preference. Among non-splitting choices,
   prefer forming an unsafe-square pair when an opponent single is 1–6 shared-route
   steps behind its destination. Exclude opponent pairs and routes that enter home
   before reaching the square. This is a proximity heuristic, not a prediction
   of the opponent's chosen move or a full path-obstruction analysis. Otherwise
   prefer non-splitting choices when splitting alternatives exist; return no
   preference if neither condition applies. This supersedes the earlier discretionary unsafe-pair splitting text.

8. **Ordinary advancement.** With equally safe options and no higher benefit,
   advance trailing shared-track pieces toward the leaders. If the only choices
   move threatened pieces without improving safety, advance the more-progressed
   piece toward home instead.

9. **Judge the full known turn.** Prefer a sequence that achieves several goals.
   Example: with 6 then 3, deploy with the six and protect an advanced piece with
   the three if both are legal. Protection need not happen on the first roll
   when it is secured before opponents act.

10. **Home-lane choices.** Between protected pieces, prefer finishing one over
    advancing another. If neither can finish and no agreed advantage distinguishes
    the moves, use a seeded random tie-break. Do not deliberately keep pieces
    unfinished merely to offer more finishing numbers.

## Settled December 12

- **Capture versus deployment:** when both are available, capture only if the
  captured piece is at relative 27 or higher (a major setback); otherwise deploy.
- Rules 1-8 are combined in `PersonalAgent.choose_move` ("Personal Agent v1"). Its
  order is listed in Project_Map.md, section 3. Rules 9 and 10 are not implemented.

## Still to settle together

Do not silently invent priorities or weights for these cases:

- Urgency beyond the agreed single-roll winning-threat model, and partial
  intervention when multiple immediate winning threats cannot all be removed.
- Partial safety improvement: fewer threats, but not complete safety.
- How blockade preservation interacts with higher-priority emergency/protection
  choices and full known-turn planning; immediate Rule 7 behavior is defined above.
- Any remaining conflicts between rules. No general random-action percentage agreed.

## Optional later feature

**Opponent modeling:** Estimate tendencies from observed choices and their legal
alternatives, not hidden strategy labels. Use estimates cautiously; forced moves
do not establish a style. Deferred until the board-based agent works. Whether
memory persists between games is undecided.
