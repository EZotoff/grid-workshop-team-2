# Decisions

## R1 — Regime router

- **Rule:** map each observation in order: any disconnected line or max rho > 0.99 → `n-1` (do-nothing agent); otherwise max rho > 0.90 → `danger` (greedy topology agent); otherwise → `safe` (do-nothing agent). Record one `route`, ask only the chosen agent to propose, verify its action, and commit it on PASS; on REJECT use the public `fallback` veto (do-nothing).
- **How it would show in the trace:** a `route` event says `safe` while `rho_max` is above 0.90, or says `n-1` because a line is disconnected while a rho-only rule would have said `safe`; or more than one `propose` appears at a step.

## R2 — Arbiter

- **Rule:** both agents propose at every step: `greedy_topology` (wrapped with confidence 0.8) and `do_nothing` (no confidence). Commit the proposal with the highest confidence; a missing confidence ranks last; a tie goes to the earlier agent in the list. Commit exactly once.
- **How it would show in the trace:** a `commit` goes to `do_nothing` while `greedy_topology` proposed with confidence 0.8, or two `commit` events land on the same step.

## R3 — Verify before commit

- **Rule:** up to 8 candidate agents each propose one distinct candidate action (shuffled with a fixed seed), with confidence `1 - index / 8`. Verify every proposal exactly once, keep the `PASS` ones, and commit the highest-confidence passing proposal. If none pass, use the emergency veto `fallback` to do nothing; candidate actions never include do-nothing, so a veto never reuses a rejected action.
- **How it would show in the trace:** a `commit` lands on a proposal whose `verify` verdict was `REJECT`, a proposal is committed without a `verify`, more than 8 `verify` calls happen in one step, or an emergency fallback appears when a proposal passed or when do-nothing was among the rejected actions.
