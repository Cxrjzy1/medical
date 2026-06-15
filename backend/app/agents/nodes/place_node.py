from typing import Any

from app.agents.state import MedicalAgentState
from app.agents.tools.place_search import infer_place_intent, search_nearby_medical_places


async def place_search_node(state: MedicalAgentState) -> dict[str, Any]:
    """Optionally call AMap to find nearby pharmacies or hospitals."""

    if not state.get("enable_place_search"):
        return {
            "nearby_places": [],
            "map_image_url": None,
            "tool_calls": [
                *state.get("tool_calls", []),
                {
                    "tool_name": "amap_place_search_tool",
                    "reason": "用户未开启附近机构查询，本轮跳过地图工具调用。",
                    "success": True,
                },
            ],
        }

    intent = infer_place_intent(
        state.get("risk_level", "unknown"),
        state.get("medicine_advice"),
        state.get("department_recommendation"),
    )
    result = await search_nearby_medical_places(
        location=state.get("location"),
        intent=intent,
    )
    has_location = bool(state.get("location"))

    return {
        "nearby_places": result.get("places", []),
        "map_image_url": result.get("map_image_url"),
        "tool_calls": [
            *state.get("tool_calls", []),
            {
                "tool_name": "amap_place_search_tool",
                "reason": (
                    "根据分诊结果和用药建议调用高德地图周边搜索，"
                    "为用户补充附近药店或医院参考位置。"
                ),
                "input_summary": f"intent={intent}, location_provided={has_location}",
                "output_summary": result.get("reason"),
                "success": bool(result.get("enabled")),
            },
        ],
    }
