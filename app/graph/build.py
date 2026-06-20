"""Assemble the Phase-1 LangGraph (AG-P1-03).

    START → orchestrator → (blocked? END : synthesizer)
            synthesizer → verifier → (passed/exhausted? END : synthesizer)

The verifier↔synthesizer loop is bounded by ``max_revisions`` (default 2), so the
graph always terminates. The LLM client is injected so endpoints and tests can
swap it.
"""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from app.core.llm_client import LLMClient
from app.graph.orchestrator import orchestrator, route_after_orchestrator
from app.graph.state import AgentState
from app.graph.synthesizer import synthesizer
from app.graph.verifier import route_after_verifier, verifier

DEFAULT_MAX_REVISIONS = 2


def build_graph(llm: LLMClient, *, max_revisions: int = DEFAULT_MAX_REVISIONS):
    """Compile the agent graph bound to ``llm``."""

    async def _synthesize(state: AgentState) -> dict:
        return await synthesizer(state, llm)

    async def _verify(state: AgentState) -> dict:
        return await verifier(state, llm, max_revisions)

    graph = StateGraph(AgentState)
    graph.add_node("orchestrator", orchestrator)
    graph.add_node("synthesizer", _synthesize)
    graph.add_node("verifier", _verify)

    graph.add_edge(START, "orchestrator")
    graph.add_conditional_edges("orchestrator", route_after_orchestrator, {"synthesizer": "synthesizer", "end": END})
    graph.add_edge("synthesizer", "verifier")
    graph.add_conditional_edges("verifier", route_after_verifier, {"synthesizer": "synthesizer", "end": END})

    return graph.compile()
