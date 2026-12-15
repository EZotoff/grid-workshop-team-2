"""R2 · Arbiter: collect proposals from two agents and commit the most confident one."""

from __future__ import annotations

from collections.abc import Sequence

from grid2op.Action import ActionSpace, BaseAction
from grid2op.Environment import Environment
from grid2op.Observation import BaseObservation

from grid_ensemble.agents.do_nothing import DoNothingAgent
from grid_ensemble.agents.greedy_topology import GreedyTopologyAgent
from grid_ensemble.agents.regime import regime_for
from grid_ensemble.contract import Proposal
from grid_ensemble.contract.agent import Emitter, GridAgent, emitting
from grid_ensemble.control import Context, Orchestrator

Agents = Sequence[GridAgent[BaseObservation, BaseAction]]


class ConfidentGreedy(GridAgent[BaseObservation, BaseAction]):
    """Wrap the greedy topology agent and attach a teaching confidence score."""

    agent_id: str = "greedy_topology"

    def __new__(cls, action_space: ActionSpace) -> "ConfidentGreedy":
        return super().__new__(cls)

    def __init__(self, action_space: ActionSpace) -> None:
        self.greedy: GreedyTopologyAgent = GreedyTopologyAgent(action_space)

    @emitting
    def propose(
        self, obs: BaseObservation, base_action: BaseAction, reward: float,
        emit: Emitter[BaseAction],
    ) -> None:
        self.greedy.propose(
            obs, base_action, reward,
            lambda proposal: emit(proposal.action, proposal.regime, confidence=0.8),
        )


def rank(proposal: Proposal[BaseAction], index: int) -> tuple[float, int]:
    """Higher confidence wins; missing confidence ranks last; ties go to the earlier agent."""
    score = proposal.confidence if proposal.confidence is not None else float("-inf")
    return score, -index


class ConfidenceArbiter(Orchestrator):
    """R2: ask every agent to propose, then commit the highest-ranked proposal once."""

    orchestrator_id: str = "confidence_arbiter"

    def act(
        self, obs: BaseObservation, reward: float, done: bool, ctx: Context
    ) -> BaseAction:
        ctx.route(regime_for(obs))
        proposals = ctx.collect(ctx.step)
        if not proposals:
            raise RuntimeError(f"step {ctx.step}: no agent proposed an action")
        winner = max(enumerate(proposals), key=lambda item: rank(item[1], item[0]))[1]
        return ctx._controller.commit(  # noqa: SLF001
            winner.agent_id, winner.action, winner.proposal_id, winner.action_digest
        )


def build(env: Environment) -> tuple[Orchestrator, Agents]:
    """Build the arbiter with two proposing agents: confident greedy and do-nothing."""
    agents: Agents = [ConfidentGreedy(env.action_space), DoNothingAgent()]
    return ConfidenceArbiter(), agents
