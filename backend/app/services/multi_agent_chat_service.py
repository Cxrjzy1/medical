from app.agents.medical_graph import MedicalGraphRunner
from app.schemas.chat import ChatResponse
from app.services.dify_service import DifyService


class MultiAgentChatService:
    """Coordinate the LangGraph-based medical Q&A workflow."""

    def __init__(self, dify_service: DifyService | None = None) -> None:
        self.dify_service = dify_service or DifyService()
        self.graph = MedicalGraphRunner(self.dify_service)

    async def answer(
        self,
        *,
        message: str,
        user: str,
        conversation_id: str | None,
        location: dict | None = None,
        enable_place_search: bool = False,
    ) -> ChatResponse:
        state = await self.graph.ainvoke(
            {
                "message": message,
                "user": user,
                "dify_conversation_id": conversation_id,
                "location": location,
                "enable_place_search": enable_place_search,
                "tool_calls": [],
            }
        )

        return ChatResponse(
            conversation_id=state.get("dify_conversation_id"),
            answer=state.get("final_answer") or state.get("rag_answer") or "",
            risk_level=state.get("risk_level", "unknown"),
            medicine_advice=state.get("medicine_advice"),
            department_recommendation=state.get("department_recommendation"),
            nearby_places=state.get("nearby_places", []),
            map_image_url=state.get("map_image_url"),
            citations=state.get("citations", []),
            safety_notice=state.get("safety_notice"),
            raw_agent_state=state,
        )
