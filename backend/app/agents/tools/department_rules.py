from app.agents.state import RiskLevel


def recommend_department(message: str, symptoms: dict, risk_level: RiskLevel) -> dict[str, object]:
    """Recommend a registration department from symptoms and risk.

    These rules are not a diagnosis engine. They provide a safe first routing
    suggestion that can be explained to the user and overridden by emergency
    triage when red flags are present.
    """

    text = message.lower()
    is_child = bool(symptoms.get("is_child"))

    if risk_level == "emergency":
        return {
            "primary": "急诊科",
            "alternatives": ["急诊外科", "急诊内科"],
            "reason": "问题中存在急症风险信号，普通门诊分诊不应延误急诊处理。",
            "confidence": 0.95,
        }

    if is_child:
        return {
            "primary": "儿科",
            "alternatives": ["儿童急诊" if risk_level in {"high", "medium"} else "全科医学科"],
            "reason": "用户描述涉及儿童，儿童用药和病情变化需要优先由儿科评估。",
            "confidence": 0.88,
        }

    keyword_rules = [
        (
            ("外伤", "摔", "割伤", "流血", "伤口", "烫伤", "烧伤"),
            "外科",
            ["急诊外科", "骨科"],
            "问题涉及外伤或伤口处理，需要外科评估。",
        ),
        (
            ("骨折", "扭伤", "关节", "腰痛", "腿痛"),
            "骨科",
            ["外科"],
            "问题涉及骨骼、关节或运动损伤，建议骨科评估。",
        ),
        (
            ("咳嗽", "感冒", "鼻塞", "流鼻涕", "咽痛", "喉咙痛", "发烧", "发热"),
            "呼吸内科",
            ["全科医学科"],
            "问题以呼吸道或感冒样症状为主，建议呼吸内科或全科医学科。",
        ),
        (
            ("腹痛", "腹泻", "拉肚子", "呕吐", "胃痛", "恶心"),
            "消化内科",
            ["急诊科"],
            "问题以消化道症状为主，建议消化内科评估。",
        ),
        (
            ("皮疹", "红疹", "瘙痒", "过敏", "荨麻疹"),
            "皮肤科",
            ["变态反应科"],
            "问题以皮肤或过敏表现为主，建议皮肤科评估。",
        ),
        (
            ("胸痛", "胸闷", "心慌", "心悸", "胸口疼"),
            "心内科",
            ["急诊科"],
            "问题涉及胸部或心血管相关不适，建议心内科评估。",
        ),
        (
            ("头痛", "头晕", "眩晕", "麻木"),
            "神经内科",
            ["全科医学科"],
            "问题涉及神经系统相关不适，建议神经内科评估。",
        ),
        (
            ("尿痛", "尿频", "血尿", "排尿"),
            "泌尿外科",
            ["肾内科"],
            "问题涉及泌尿系统症状，建议泌尿外科或肾内科评估。",
        ),
        (
            ("牙痛", "牙龈", "口腔", "口腔溃疡"),
            "口腔科",
            [],
            "问题以口腔或牙齿症状为主，建议口腔科评估。",
        ),
        (
            ("眼痛", "眼睛", "视力", "看不清"),
            "眼科",
            [],
            "问题涉及眼部或视力异常，建议眼科评估。",
        ),
        (
            ("耳朵", "鼻炎", "耳痛", "鼻塞", "咽喉"),
            "耳鼻喉科",
            ["呼吸内科"],
            "问题涉及耳鼻喉相关症状，建议耳鼻喉科评估。",
        ),
    ]

    for keywords, primary, alternatives, reason in keyword_rules:
        if any(keyword in text for keyword in keywords):
            return {
                "primary": primary,
                "alternatives": alternatives,
                "reason": reason,
                "confidence": 0.82,
            }

    return {
        "primary": "全科医学科",
        "alternatives": ["普通内科"],
        "reason": "当前症状信息较少，可先由全科或普通内科进行初步评估。",
        "confidence": 0.58,
    }
