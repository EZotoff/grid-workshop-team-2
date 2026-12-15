# RT answer — a passing check in a losing run

## Seam trace

- **Step 1** of `grid_ensemble/observability/seam_artifact/trace.jsonl` has one `verify` event: `greedy`, `sim_rho_max = 0.8`, `sim_done = false`, `sim_exception_count = 0`, `verdict = PASS`. The step ends with a `commit` by `greedy`.
- Every line of the seam trace has `"scenario": null`. It is a reading example, not a record of the replay below.

## Replay of the first dev chronic

- Scenario: `2035-01-15_8` (first dev chronic). The do-nothing replay ends in **`game_over` at step 93** (`build/rungs/rt/rt-dev/scores.json`: `outcome = game_over`, `steps = 93`, `total_steps = 2017`, `raw = -100.0`, `score = 0.0`).
- **Step 78** of `build/rungs/rt/rt-dev/trace.jsonl` has a passing `verify`: `do_nothing`, `sim_rho_max = 0.9928855299949646`, `sim_done = false`, `sim_exception_count = 0`, `verdict = PASS`, followed by a `commit` of the same action. Steps 79–93 have `verdict = REJECT`; at step 93 `sim_done = true` and `sim_exception_count = 1`, and the episode ends in blackout.

## Why a pass and a later blackout are compatible

`simulate` checks only one step ahead: it asks whether this action is feasible for the next state and keeps line loading at or below 1.0. It does not check whether the policy or the later trajectory survives the whole chronic. Acting with the do-nothing policy can pass one-step checks while line loading and stress build up across steps, until the grid becomes unrecoverable at step 93. A passing `verify` proves one-step feasibility, not long-term survival.
