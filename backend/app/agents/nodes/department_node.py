from typing import Any

from app.agents.state import MedicalAgentState
from app.agents.tools.department_rules import recommend_department


async def department_node(state: MedicalAgentState) -> dict[str, Any]:
    """Recommend a clinic department after risk triage."""

    recommendation = recommend_department(
        state["message"],
        state.get("symptoms", {}),
        state.get("risk_level", "unknown"),
    )
    return {
        "department_recommendation": recommendation,
        "tool_calls": [
            *state.get("tool_calls", []),
            {
                "tool_name": "department_router_tool",
                "reason": "根据症状、儿童标记、外伤标记和风险等级推荐挂号科室。",
                "output_summary": str(recommendation.get("primary")),
                "success": True,
            },
        ],
    }
