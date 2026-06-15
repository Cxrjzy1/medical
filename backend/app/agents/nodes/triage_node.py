from typing import Any

from app.agents.state import MedicalAgentState
from app.agents.tools.emergency_rules import assess_emergency_risk


async def triage_node(state: MedicalAgentState) -> dict[str, Any]:
    """Assess urgent-care risk before giving normal advice."""

    result = assess_emergency_risk(state["message"], state.get("symptoms", {}))
    return {
        "risk_level": result["risk_level"],
        "red_flags": result["red_flags"],
        "tool_calls": [
            *state.get("tool_calls", []),
            {
                "tool_name": "emergency_rule_tool",
                "reason": "检查胸痛、呼吸困难、严重外伤、出血不止等急症红旗信号。",
                "output_summary": f"风险等级：{result['risk_level']}",
                "success": True,
            },
        ],
    }
