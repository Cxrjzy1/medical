from datetime import datetime

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = None
    anonymous_session_id: str | None = None
    location: dict[str, float | str] | None = None
    enable_place_search: bool = False


class Citation(BaseModel):
    title: str
    source_name: str | None = None
    source_url: str | None = None
    document_id: str | None = None
    segment_id: str | None = None
    quote: str | None = None
    score: float | None = None


class AgentToolCall(BaseModel):
    tool_name: str
    reason: str
    input_summary: str | None = None
    output_summary: str | None = None
    success: bool = True


class ChatResponse(BaseModel):
    conversation_id: str | None = None
    answer: str
    risk_level: str = "low"
    medicine_advice: dict | None = None
    department_recommendation: dict | None = None
    nearby_places: list[dict] = Field(default_factory=list)
    map_image_url: str | None = None
    citations: list[Citation] = Field(default_factory=list)
    safety_notice: str | None = None
    raw_agent_state: dict | None = Field(default=None, exclude=True)


class ConversationSummary(BaseModel):
    id: str
    title: str | None
    risk_level: str
    created_at: datetime
    updated_at: datetime


class MessageDetail(BaseModel):
    id: str
    role: str
    content: str
    risk_level: str | None = None
    created_at: datetime


class ConversationMessagesResponse(BaseModel):
    conversation: ConversationSummary
    messages: list[MessageDetail] = Field(default_factory=list)


class DeleteConversationResponse(BaseModel):
    conversation_id: str
    deleted: bool = True
