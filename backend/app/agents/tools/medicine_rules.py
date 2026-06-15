from app.agents.state import RiskLevel


def recommend_otc_medicine(
    message: str,
    symptoms: dict,
    risk_level: RiskLevel,
) -> dict[str, object]:
    """Return conservative OTC medicine references for common low-risk symptoms."""

    text = message.lower()

    if risk_level in {"high", "emergency"}:
        return {
            "type": "avoid_self_medication",
            "items": [],
            "note": "当前描述存在较高风险，不建议自行用药，应尽快就医或前往急诊。",
        }

    if symptoms.get("is_child"):
        return {
            "type": "consult_doctor_or_pharmacist",
            "items": [],
            "note": "儿童用药需要结合年龄、体重和既往病史，建议先咨询儿科医生或药师。",
        }

    items: list[dict[str, str]] = []

    if any(keyword in text for keyword in ("感冒", "发烧", "发热", "头痛", "肌肉酸痛")):
        items.append(
            {
                "name": "对乙酰氨基酚或布洛芬",
                "purpose": "用于退热、缓解头痛或肌肉酸痛等不适。",
                "warning": (
                    "请按说明书使用；肝肾功能异常、胃溃疡、饮酒、孕期或过敏史"
                    "人群需先咨询医生或药师。"
                ),
            }
        )

    if any(keyword in text for keyword in ("鼻塞", "流鼻涕", "打喷嚏")):
        items.append(
            {
                "name": "常见抗过敏或缓解鼻部症状的非处方药",
                "purpose": "用于缓解流涕、喷嚏、鼻塞等症状。",
                "warning": "部分药物可能导致嗜睡或影响血压，驾驶、高血压、心血管疾病患者需谨慎。",
            }
        )

    if any(keyword in text for keyword in ("咳嗽", "咳痰")):
        items.append(
            {
                "name": "止咳或化痰类非处方药",
                "purpose": "用于短期缓解咳嗽、痰多等症状。",
                "warning": "若咳嗽超过一周、伴高热、胸痛、呼吸困难或痰中带血，应及时就医。",
            }
        )

    if not items:
        return {
            "type": "none",
            "items": [],
            "note": "当前信息不足，不给出具体药品建议。可补充症状持续时间、年龄、体温和既往病史。",
        }

    return {
        "type": "otc_reference",
        "items": items,
        "note": "药品建议仅供非处方药参考，不能替代医生诊疗；请严格阅读说明书或咨询医生、药师。",
    }
