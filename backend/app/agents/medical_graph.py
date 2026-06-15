from collections.abc import Awaitable, Callable
from typing import Any

from app.agents.nodes.department_node import department_node
from app.agents.nodes.medicine_node import medicine_node
from app.agents.nodes.place_node import place_search_node
from app.agents.nodes.rag_node import dify_rag_node
from app.agents.nodes.safety_node import safety_node
from app.agents.nodes.symptom_node import symptom_analysis_node
from app.agents.nodes.triage_node import triage_node
from app.agents.state import MedicalAgentState
from app.services.dify_service import DifyService


class MedicalGraphRunner:
    """Run the medical Agent workflow through LangGraph when available.

    The sequential fallback keeps local development and tests usable before the
    new dependency is installed. Production should install `langgraph`, at which
    point the same node functions are executed by StateGraph.
    """

    def __init__(self, dify_service: DifyService | None = None) -> None:
        self.dify_service = dify_service or DifyService()
        self._compiled_graph = self._build_langgraph()

    async def ainvoke(self, initial_state: MedicalAgentState) -> MedicalAgentState:
        if self._compiled_graph is not None:
            return await self._compiled_graph.ainvoke(initial_state)

        return await self._run_sequential(initial_state)

    def _build_langgraph(self) -> Any | None:
        try:
            from langgraph.graph import END, START, StateGraph
        except ImportError:
            return None

        async def rag_with_service(state: MedicalAgentState) -> dict[str, Any]:
            return await dify_rag_node(state, self.dify_service)

        graph = StateGraph(MedicalAgentState)
        graph.add_node("symptom_analysis", symptom_analysis_node)
        graph.add_node("triage", triage_node)
        graph.add_node("rag", rag_with_service)
        graph.add_node("medicine", medicine_node)
        graph.add_node("department", department_node)
        graph.add_node("place_search", place_search_node)
        graph.add_node("safety", safety_node)

        graph.add_edge(START, "symptom_analysis")
        graph.add_edge("symptom_analysis", "triage")
        graph.add_edge("triage", "rag")
        graph.add_edge("rag", "medicine")
        graph.add_edge("medicine", "department")
        graph.add_edge("department", "place_search")
        graph.add_edge("place_search", "safety")
        graph.add_edge("safety", END)
        return graph.compile()

    async def _run_sequential(self, initial_state: MedicalAgentState) -> MedicalAgentState:
        state = dict(initial_state)
        for node in self._sequential_nodes():
            updates = await node(state)
            state.update(updates)
        return state

    def _sequential_nodes(
        self,
    ) -> list[Callable[[MedicalAgentState], Awaitable[dict[str, Any]]]]:
        async def rag_with_service(state: MedicalAgentState) -> dict[str, Any]:
            return await dify_rag_node(state, self.dify_service)

        return [
            symptom_analysis_node,
            triage_node,
            rag_with_service,
            medicine_node,
            department_node,
            place_search_node,
            safety_node,
        ]
