"""R1 · Regime router: route each step to one shipped agent by grid stress."""

from collections.abc import Sequence

from grid2op.Action import BaseAction
from grid2op.Environment import Environment
from grid2op.Observation import BaseObservation

from grid_ensemble.agents.do_nothing import DoNothingAgent
from grid_ensemble.agents.greedy_topology import GreedyTopologyAgent
from grid_ensemble.contract import GridAgent
from grid_ensemble.control import Context, Orchestrator

Agents = Sequence[GridAgent[BaseObservation, BaseAction]]


def regime_for(obs: BaseObservation) -> str:
    """Apply the brief's ordered rules: disconnected or rho > 0.99, then rho > 0.90, else safe."""
    if not obs.line_status.all() or float(obs.rho.max()) > 0.99:
        return "n-1"
    if float(obs.rho.max()) > 0.90:
        return "danger"
    return "safe"


class RegimeRouter(Orchestrator):
    """Route a step to the agent chosen for the measured regime."""

    orchestrator_id: str = "regime_router"

    def __init__(self, by_regime: dict[str, GridAgent[BaseObservation, BaseAction]]) -> None:
        self.by_regime = by_regime

    def act(
        self, obs: BaseObservation, reward: float, done: bool, ctx: Context
    ) -> BaseAction:
        regime = regime_for(obs)
        ctx.route(regime)
        chosen = self.by_regime[regime]
        everyone = list(ctx.agents)
        try:
            ctx.agents[:] = [chosen]
            proposals = ctx.collect(ctx.step)
        finally:
            ctx.agents[:] = everyone
        if len(proposals) != 1:
            raise RuntimeError(f"step {ctx.step}: expected one proposal from {chosen.agent_id}")
        proposal = proposals[0]
        # R1 routes and commits only; verification is the R3 rung.
        return ctx._controller.commit(  # noqa: SLF001
            chosen.agent_id, proposal.action, proposal.proposal_id, proposal.action_digest
        )


def build(env: Environment) -> tuple[Orchestrator, Agents]:
    """Build the router and the three shipped agents, one per regime."""
    safe = DoNothingAgent()
    action = GreedyTopologyAgent(env.action_space)
    agents: Agents = [safe, action]
    router = RegimeRouter({"safe": safe, "danger": action, "n-1": action})
    return router, agents
