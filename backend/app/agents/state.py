from typing import Any, Literal, TypedDict

RiskLevel = Literal["low", "medium", "high", "emergency", "unknown"]


class MedicalAgentState(TypedDict, total=False):
    """Shared state passed through the medical multi-agent graph.

    The graph deliberately keeps state JSON-serializable because the same shape
    can later be saved to MySQL metadata, returned by the API, or inspected in
    logs when debugging an Agent run.
    """

    message: str
    user: str
    conversation_id: str | None
    dify_conversation_id: str | None
    location: dict[str, float | str] | None
    enable_place_search: bool
    symptoms: dict[str, Any]
    risk_level: RiskLevel
    red_flags: list[str]
    rag_answer: str
    citations: list[dict[str, Any]]
    dify_response: dict[str, Any]
    medicine_advice: dict[str, Any] | None
    department_recommendation: dict[str, Any]
    nearby_places: list[dict[str, Any]]
    map_image_url: str | None
    safety_notice: str
    final_answer: str
    tool_calls: list[dict[str, Any]]
