"""R3 · Verify before committing: test candidate proposals, commit the best passing one."""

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

SAMPLE_SIZE: Final = 8
Agents = list[GridAgent[BaseObservation, BaseAction]]


class CandidatePool:
    """Shared candidate action list for the current step."""

    def __init__(self, action_space: ActionSpace) -> None:
        self.space: ActionSpace = action_space
        self.rng: Random = Random(0)
        self.actions: list[BaseAction] = []


class CandidateSlot(GridAgent[BaseObservation, BaseAction]):
    """One agent that proposes at most one candidate action per step."""

    agent_id: str = "candidate"

    def __new__(cls, pool: CandidatePool, index: int) -> "CandidateSlot":
        return super().__new__(cls)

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
            emit(
                self.pool.actions[self.index],
                regime_for(obs),
                confidence=1.0 - self.index / SAMPLE_SIZE,
            )


class VerifiedCommitArbiter(Orchestrator):
    """R3: verify every proposal, commit the best passing one, or veto to do nothing."""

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
        winner = max(
            enumerate(passing),
            key=lambda item: (
                item[1].confidence if item[1].confidence is not None else float("-inf"),
                -item[0],
            ),
        )[1]
        return ctx.commit(winner)


def build(env: Environment) -> tuple[Orchestrator, Agents]:
    """Build the verified arbiter with 8 candidate-slot agents."""
    pool = CandidatePool(env.action_space)
    return VerifiedCommitArbiter(pool), [CandidateSlot(pool, index) for index in range(SAMPLE_SIZE)]
