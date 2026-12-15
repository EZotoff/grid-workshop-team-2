"""R4 · Fall back when the first choice fails: try greedy, then a verified do-nothing, else veto."""

from __future__ import annotations

from typing import Final

from grid2op.Action import BaseAction
from grid2op.Environment import Environment
from grid2op.Observation import BaseObservation

from grid_ensemble.agents.do_nothing import DoNothingAgent
from grid_ensemble.agents.greedy_topology import GreedyTopologyAgent
from grid_ensemble.agents.regime import regime_for
from grid_ensemble.contract import Fallback, GridAgent
from grid_ensemble.control import Context, Orchestrator

Agents = list[GridAgent[BaseObservation, BaseAction]]


class FallbackArbiter(Orchestrator):
    """R4: commit greedy topology first; on rejection, switch to a verified do-nothing."""

    orchestrator_id: str = "fallback_arbiter"

    def act(
        self, obs: BaseObservation, reward: float, done: bool, ctx: Context
    ) -> BaseAction:
        ctx.route(regime_for(obs))
        topology, conservative = ctx.collect(ctx.step)
        if ctx.verify(topology) == "PASS":
            return ctx.commit(topology)
        if ctx.verify(conservative) == "PASS":
            ctx._controller.record(  # noqa: SLF001 - public Context.fallback only commits do-nothing
                Fallback(
                    kind="fallback",
                    step=ctx.step,
                    from_agent=topology.agent_id,
                    to_agent=conservative.agent_id,
                    reason="first proposal rejected by simulate",
                )
            )
            return ctx.commit(conservative)
        return ctx.fallback("veto", "no feasible change; veto and do nothing")


def build(env: Environment) -> tuple[Orchestrator, Agents]:
    """Build the fallback arbiter with greedy first and do-nothing as the alternative."""
    topology = GreedyTopologyAgent(env.action_space)
    conservative = DoNothingAgent()
    return FallbackArbiter(), [topology, conservative]
