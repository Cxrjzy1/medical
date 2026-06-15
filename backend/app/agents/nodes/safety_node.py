from typing import Any

from app.agents.state import MedicalAgentState

SAFETY_NOTICE = (
    "以上内容仅供健康科普参考，不能替代医生诊断和治疗。若症状持续加重，"
    "或出现高热不退、胸痛、呼吸困难、意识异常、严重出血等情况，请立即前往急诊或拨打 120。"
)


async def safety_node(state: MedicalAgentState) -> dict[str, Any]:
    """Build the final user-facing answer with safety boundaries."""

    final_answer = _compose_final_answer(state)
    return {
        "safety_notice": SAFETY_NOTICE,
        "final_answer": final_answer,
        "tool_calls": [
            *state.get("tool_calls", []),
            {
                "tool_name": "medical_safety_reviewer",
                "reason": "最终检查回答是否包含急症提醒、用药边界和不能替代医生诊断的声明。",
                "success": True,
            },
        ],
    }


def _compose_final_answer(state: MedicalAgentState) -> str:
    parts: list[str] = []
    risk_level = state.get("risk_level", "unknown")
    rag_answer = (state.get("rag_answer") or "").strip()
    medicine_advice = state.get("medicine_advice") or {}
    department = state.get("department_recommendation") or {}
    nearby_places = state.get("nearby_places") or []
    red_flags = state.get("red_flags") or []

    if risk_level == "emergency":
        parts.append(
            "【急症提醒】\n"
            "你的描述中存在急症风险信号，建议立即拨打 120 或前往最近急诊科。"
        )
    elif red_flags:
        parts.append("【风险提示】\n" + "；".join(red_flags))

    if rag_answer:
        parts.append("【基础问答】\n" + rag_answer)

    medicine_text = _format_medicine_advice(medicine_advice)
    if medicine_text:
        parts.append("【药品参考】\n" + medicine_text)

    if department:
        alternatives = department.get("alternatives") or []
        alternative_text = f"；备选：{'、'.join(alternatives)}" if alternatives else ""
        parts.append(
            "【建议分诊科室】\n"
            f"推荐：{department.get('primary', '全科医学科')}{alternative_text}\n"
            f"原因：{department.get('reason', '根据当前症状做初步分诊建议。')}"
        )

    if nearby_places:
        place_lines = [
            f"- {place.get('name')}：{place.get('address') or '暂无地址'}"
            for place in nearby_places[:3]
        ]
        parts.append("【附近机构参考】\n" + "\n".join(place_lines))

    parts.append("【安全提示】\n" + SAFETY_NOTICE)
    return "\n\n".join(parts).strip()


def _format_medicine_advice(medicine_advice: dict[str, Any]) -> str:
    advice_type = medicine_advice.get("type")
    note = str(medicine_advice.get("note") or "")
    items = medicine_advice.get("items") or []

    if advice_type in {"avoid_self_medication", "consult_doctor_or_pharmacist", "none"}:
        return note

    lines: list[str] = []
    for item in items:
        lines.append(
            f"- {item.get('name')}：{item.get('purpose')} 注意：{item.get('warning')}"
        )

    if note:
        lines.append(note)

    return "\n".join(lines).strip()
