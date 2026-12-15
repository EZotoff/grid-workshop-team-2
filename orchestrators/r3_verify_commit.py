"""R3 · Verify before committing: test candidate proposals, commit the first passing one."""

from __future__ import annotations

from random import Random
from typing import Final

from grid2op.Action import ActionSpace, BaseAction
from grid2op.Environment import Environment
from grid2op.Observation import BaseObservation

from grid_ensemble.agents.greedy_topology import _candidates
from grid_ensemble.agents.regime import regime_for
from grid_ensemble.contract.agent import Emitter, GridAgent, emitting
from grid_ensemble.control import Context, Orchestrator

SAMPLE_SIZE: Final = 8  # matches simulate_per_step in limits.toml
Agents = list[GridAgent[BaseObservation, BaseAction]]


class CandidatePool:
    """Shuffled candidate action list for the current step."""

    def __init__(self, action_space: ActionSpace, seed: int = 0) -> None:
        self.space: ActionSpace = action_space
        self.rng: Random = Random(seed)
        self.actions: list[BaseAction] = []


class CandidateAgent(GridAgent[BaseObservation, BaseAction]):
    """Propose the candidate action at its fixed index in the shuffled list."""

    agent_id: str = "candidate"

    def __init__(self, pool: CandidatePool, index: int) -> None:
        self.agent_id = f"candidate-{index}"
        self.pool: CandidatePool = pool
        self.index: int = index

    @emitting
    def propose(
        self, obs: BaseObservation, base_action: BaseAction, reward: float,
        emit: Emitter[BaseAction],
    ) -> None:
        if self.index < len(self.pool.actions):
            emit(self.pool.actions[self.index], regime_for(obs))


class VerifiedCommitArbiter(Orchestrator):
    """R3: verify every proposal, commit the first passing one, or veto to do nothing."""

    orchestrator_id: str = "verified_commit"

    def __init__(self, pool: CandidatePool) -> None:
        self.pool: CandidatePool = pool

    def act(
        self, obs: BaseObservation, reward: float, done: bool, ctx: Context
    ) -> BaseAction:
        ctx.route(regime_for(obs))
        self.pool.actions = _candidates(self.pool.space, obs)
        self.pool.rng.shuffle(self.pool.actions)
        passing = [
            proposal for proposal in ctx.collect(ctx.step)
            if ctx.verify(proposal) == "PASS"
        ]
        if not passing:
            return ctx.fallback("veto", "no verified feasible proposal; veto to do nothing")
        return ctx.commit(passing[0])


def build(env: Environment) -> tuple[Orchestrator, Agents]:
    """Build the verified arbiter with one agent per candidate slot."""
    pool = CandidatePool(env.action_space)
    agents: Agents = [CandidateAgent(pool, index) for index in range(SAMPLE_SIZE)]
    return VerifiedCommitArbiter(pool), agents
