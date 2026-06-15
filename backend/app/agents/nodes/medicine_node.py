from typing import Any

from app.agents.state import MedicalAgentState
from app.agents.tools.medicine_rules import recommend_otc_medicine


async def medicine_node(state: MedicalAgentState) -> dict[str, Any]:
    """Provide conservative OTC reference advice when the case is low risk."""

    medicine_advice = recommend_otc_medicine(
        state["message"],
        state.get("symptoms", {}),
        state.get("risk_level", "unknown"),
    )
    return {
        "medicine_advice": medicine_advice,
        "tool_calls": [
            *state.get("tool_calls", []),
            {
                "tool_name": "medicine_reference_tool",
                "reason": "仅在普通低风险症状下给出非处方药参考，并过滤儿童、急症和高风险场景。",
                "output_summary": str(medicine_advice.get("type")),
                "success": True,
            },
        ],
    }
