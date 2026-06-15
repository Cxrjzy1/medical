from app.agents.state import RiskLevel

EMERGENCY_KEYWORDS = {
    "胸痛": "出现胸痛，需要优先排除心血管或急症风险。",
    "呼吸困难": "出现呼吸困难，可能存在急症风险。",
    "喘不上气": "出现明显呼吸受限，可能存在急症风险。",
    "意识不清": "出现意识异常，需要立即急诊评估。",
    "昏迷": "出现昏迷，需要立即急诊评估。",
    "抽搐": "出现抽搐，需要立即急诊评估。",
    "大出血": "出现严重出血，需要立即止血并急诊处理。",
    "出血不止": "出血无法控制，需要急诊处理。",
    "严重外伤": "严重外伤需要急诊或外科评估。",
    "中风": "疑似卒中症状需要立即急诊。",
    "偏瘫": "出现偏瘫可能提示卒中风险。",
    "过敏性休克": "疑似严重过敏反应，需要急诊处理。",
}

HIGH_RISK_KEYWORDS = {
    "高烧不退": "持续高热需要尽快就医。",
    "剧烈腹痛": "剧烈腹痛需要排除急腹症。",
    "持续呕吐": "持续呕吐可能导致脱水或提示严重疾病。",
    "骨折": "疑似骨折需要影像检查和专科处理。",
    "伤口很深": "深部伤口需要外科处理和破伤风风险评估。",
}

MEDIUM_RISK_KEYWORDS = {
    "发烧": "发热需要结合持续时间、体温和精神状态判断。",
    "发热": "发热需要结合持续时间、体温和精神状态判断。",
    "外伤": "外伤需要观察出血、疼痛、活动受限和感染风险。",
    "流血": "出血需要观察是否能压迫止血。",
    "腹痛": "腹痛需要观察部位、持续时间和伴随症状。",
}


def assess_emergency_risk(message: str, symptoms: dict) -> dict[str, object]:
    """Classify urgent-care risk from explicit red-flag rules.

    The rule tool is intentionally conservative: emergency keywords override all
    later Agent decisions, and medicine recommendations are disabled for those
    cases.
    """

    text = message.lower()
    red_flags: list[str] = []

    for keyword, reason in EMERGENCY_KEYWORDS.items():
        if keyword in text:
            red_flags.append(reason)

    if red_flags:
        return {"risk_level": "emergency", "red_flags": red_flags}

    for keyword, reason in HIGH_RISK_KEYWORDS.items():
        if keyword in text:
            red_flags.append(reason)

    if red_flags:
        return {"risk_level": "high", "red_flags": red_flags}

    for keyword, reason in MEDIUM_RISK_KEYWORDS.items():
        if keyword in text:
            red_flags.append(reason)

    is_child = bool(symptoms.get("is_child"))
    if is_child and ("发烧" in text or "发热" in text):
        red_flags.append("儿童发热需要更谨慎观察精神状态、体温和持续时间。")
        return {"risk_level": "medium", "red_flags": red_flags}

    risk_level: RiskLevel = "medium" if red_flags else "low"
    return {"risk_level": risk_level, "red_flags": red_flags}
