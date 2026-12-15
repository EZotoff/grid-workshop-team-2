# Decisions

## R1 — Regime router

- **Rule:** map each observation in order: any disconnected line or max rho > 0.99 → `n-1` (greedy topology agent); otherwise max rho > 0.90 → `danger` (greedy topology agent); otherwise → `safe` (do-nothing agent). Record one `route`, ask only the chosen agent to propose, and commit its action.
- **How it would show in the trace:** a `route` event says `safe` while `rho_max` is above 0.90, or says `n-1` because a line is disconnected while a rho-only rule would have said `safe`; or more than one `propose` appears at a step.
