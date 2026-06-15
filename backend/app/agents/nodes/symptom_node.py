from typing import Any

from app.agents.state import MedicalAgentState

CHILD_KEYWORDS = ("孩子", "小孩", "儿童", "宝宝", "婴儿", "幼儿", "小朋友")
TRAUMA_KEYWORDS = ("外伤", "摔", "摔倒", "割伤", "伤口", "流血", "骨折", "扭伤", "烫伤", "烧伤")


async def symptom_analysis_node(state: MedicalAgentState) -> dict[str, Any]:
    """Extract a practical symptom summary for downstream medical agents."""

    message = state["message"]
    symptoms = {
        "is_child": any(keyword in message for keyword in CHILD_KEYWORDS),
        "has_trauma": any(keyword in message for keyword in TRAUMA_KEYWORDS),
        "mentions_fever": any(keyword in message for keyword in ("发烧", "发热", "高烧", "低烧")),
        "mentions_pain": any(keyword in message for keyword in ("痛", "疼", "酸痛")),
        "raw_text": message,
    }

    return {
        "symptoms": symptoms,
        "tool_calls": [
            *state.get("tool_calls", []),
            {
                "tool_name": "symptom_keyword_extractor",
                "reason": "先提取儿童、外伤、发热和疼痛等关键信息，供后续分诊和科室推荐使用。",
                "success": True,
            },
        ],
    }
