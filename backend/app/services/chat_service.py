import json
import re
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.agent_tool_call import AgentToolCall as AgentToolCallModel
from app.models.citation import Citation as CitationModel
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.schemas.chat import (
    AgentToolCall,
    ChatRequest,
    ChatResponse,
    Citation,
    ConversationMessagesResponse,
    ConversationSummary,
    DeleteConversationResponse,
    MessageDetail,
)
from app.services.dify_service import DifyService
from app.services.multi_agent_chat_service import MultiAgentChatService

SAFETY_NOTICE = (
    "This answer is for general health education only and cannot replace diagnosis "
    "or treatment by a licensed clinician. Seek in-person care promptly for urgent "
    "or worsening symptoms."
)


class ChatService:
    def __init__(self, db: Session | None = None, dify_service: DifyService | None = None) -> None:
        self.db = db
        self.dify_service = dify_service or DifyService()

    async def anonymous_chat(self, payload: ChatRequest) -> ChatResponse:
        """Answer an anonymous question through Dify Agent/RAG without saving it.

        Anonymous Q&A intentionally does not create MySQL conversations or messages.
        This keeps the no-login experience lightweight and avoids storing medical
        questions before the user has accepted an authenticated history feature.
        """
        request_user = f"anonymous-{uuid4()}"
        response = await MultiAgentChatService(self.dify_service).answer(
            message=payload.message,
            user=request_user,
            conversation_id=None,
            location=payload.location,
            enable_place_search=payload.enable_place_search,
        )

        response.conversation_id = None
        return response

    async def answer(self, payload: ChatRequest, *, anonymous: bool) -> ChatResponse:
        if anonymous:
            return await self.anonymous_chat(payload)

        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="authenticated_chat_requires_current_user",
        )

    async def authenticated_chat(self, payload: ChatRequest, current_user: User) -> ChatResponse:
        """Answer a logged-in user's question and persist the full audit trail.

        This is the authenticated counterpart to anonymous_chat:
        1. Load or create the user's conversation.
        2. Save the user's question before calling Dify.
        3. Call Dify Agent/RAG with the Dify conversation ID when available.
        4. Save the assistant answer, RAG citations, and tool-call explanations.

        The route already resolved current_user from JWT, so this method never trusts
        a user_id from the request body.
        """
        if self.db is None:
            raise RuntimeError("ChatService.authenticated_chat requires a database session")

        conversation = self._get_or_create_conversation(payload, current_user)
        self._save_user_message(conversation.id, payload.message)

        response = await MultiAgentChatService(self.dify_service).answer(
            message=payload.message,
            user=f"user-{current_user.id}",
            conversation_id=conversation.dify_conversation_id,
            location=payload.location,
            enable_place_search=payload.enable_place_search,
        )

        agent_state = response.raw_agent_state or {}
        dify_response = agent_state.get("dify_response") or {}
        answer = response.answer
        risk_level = response.risk_level
        citations = response.citations
        tool_calls = self._agent_tool_calls_from_state(agent_state)

        conversation.dify_conversation_id = (
            dify_response.get("conversation_id") or conversation.dify_conversation_id
        )
        conversation.risk_level = risk_level

        assistant_message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=answer,
            risk_level=risk_level,
            dify_message_id=dify_response.get("message_id"),
            dify_task_id=dify_response.get("task_id"),
            raw_metadata={
                "dify_metadata": dify_response.get("metadata"),
                "agent_state": self._public_agent_metadata(agent_state),
            },
        )
        self.db.add(assistant_message)
        self.db.flush()

        for citation in citations:
            self.db.add(
                CitationModel(
                    message_id=assistant_message.id,
                    title=citation.title,
                    source_name=citation.source_name,
                    source_url=citation.source_url,
                    document_id=citation.document_id,
                    segment_id=citation.segment_id,
                    quote=citation.quote,
                    score=citation.score,
                )
            )

        for tool_call in tool_calls:
            self.db.add(
                AgentToolCallModel(
                    conversation_id=conversation.id,
                    message_id=assistant_message.id,
                    tool_name=tool_call.tool_name,
                    reason=tool_call.reason,
                    input_summary=tool_call.input_summary,
                    output_summary=tool_call.output_summary,
                    success=tool_call.success,
                )
            )

        self.db.commit()

        return ChatResponse(
            conversation_id=conversation.id,
            answer=answer,
            risk_level=risk_level,
            medicine_advice=response.medicine_advice,
            department_recommendation=response.department_recommendation,
            nearby_places=response.nearby_places,
            map_image_url=response.map_image_url,
            citations=response.citations,
            safety_notice=response.safety_notice,
        )

    def _agent_tool_calls_from_state(self, agent_state: dict[str, Any]) -> list[AgentToolCall]:
        tool_calls: list[AgentToolCall] = []
        for item in agent_state.get("tool_calls") or []:
            if not isinstance(item, dict):
                continue
            tool_calls.append(
                AgentToolCall(
                    tool_name=str(item.get("tool_name") or "medical_agent_tool"),
                    reason=str(item.get("reason") or "Medical Agent workflow used this tool."),
                    input_summary=self._string_or_none(item.get("input_summary")),
                    output_summary=self._string_or_none(item.get("output_summary")),
                    success=bool(item.get("success", True)),
                )
            )
        return tool_calls

    def _public_agent_metadata(self, agent_state: dict[str, Any]) -> dict[str, Any]:
        return {
            "symptoms": agent_state.get("symptoms"),
            "risk_level": agent_state.get("risk_level"),
            "red_flags": agent_state.get("red_flags"),
            "medicine_advice": agent_state.get("medicine_advice"),
            "department_recommendation": agent_state.get("department_recommendation"),
            "nearby_places": agent_state.get("nearby_places"),
            "map_image_url": agent_state.get("map_image_url"),
        }

    def list_conversations(self, current_user: User) -> list[ConversationSummary]:
        """List saved conversations owned by the current user.

        History endpoints must always filter by current_user.id. The client never
        supplies user_id, which prevents one user from enumerating another user's
        medical Q&A history.
        """
        if self.db is None:
            raise RuntimeError("ChatService.list_conversations requires a database session")

        statement = (
            select(Conversation)
            .where(Conversation.user_id == current_user.id)
            .order_by(Conversation.updated_at.desc(), Conversation.created_at.desc())
        )
        conversations = self.db.scalars(statement).all()

        return [
            ConversationSummary(
                id=conversation.id,
                title=conversation.title,
                risk_level=conversation.risk_level,
                created_at=conversation.created_at,
                updated_at=conversation.updated_at,
            )
            for conversation in conversations
        ]

    def get_conversation(self, conversation_id: str, current_user: User) -> ConversationSummary:
        """Return one saved conversation summary for the current user.

        This is useful when the frontend opens a chat detail page and needs the
        title/risk metadata before or alongside the message list. Ownership is
        checked here so route handlers do not duplicate sensitive-history checks.
        """
        if self.db is None:
            raise RuntimeError("ChatService.get_conversation requires a database session")

        conversation = self.db.get(Conversation, conversation_id)
        if not conversation or conversation.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="conversation_not_found",
            )

        return self._conversation_summary(conversation)

    def get_conversation_messages(
        self,
        conversation_id: str,
        current_user: User,
    ) -> ConversationMessagesResponse:
        """Return one conversation's messages with citations and tool calls.

        Medical chat history is sensitive. We first verify that the conversation
        belongs to current_user, then load only records under that conversation.
        """
        if self.db is None:
            raise RuntimeError(
                "ChatService.get_conversation_messages requires a database session"
            )

        conversation = self.db.get(Conversation, conversation_id)
        if not conversation or conversation.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="conversation_not_found",
            )

        messages = self.db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_at.asc())
        ).all()

        return ConversationMessagesResponse(
            conversation=self._conversation_summary(conversation),
            messages=[
                MessageDetail(
                    id=message.id,
                    role=message.role,
                    content=message.content,
                    risk_level=message.risk_level,
                    created_at=message.created_at,
                )
                for message in messages
            ],
        )

    def delete_conversation(
        self,
        conversation_id: str,
        current_user: User,
    ) -> DeleteConversationResponse:
        """Delete one conversation owned by the current user.

        We explicitly remove child rows first because not every deployment enables
        database-level cascade rules. This keeps MySQL data consistent across local,
        staging, and production environments.
        """
        if self.db is None:
            raise RuntimeError("ChatService.delete_conversation requires a database session")

        conversation = self.db.get(Conversation, conversation_id)
        if not conversation or conversation.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="conversation_not_found",
            )

        message_ids = list(
            self.db.scalars(
                select(Message.id).where(Message.conversation_id == conversation.id)
            ).all()
        )

        if message_ids:
            self.db.execute(
                delete(CitationModel).where(CitationModel.message_id.in_(message_ids))
            )
            self.db.execute(
                delete(AgentToolCallModel).where(
                    AgentToolCallModel.message_id.in_(message_ids)
                )
            )

        self.db.execute(delete(Message).where(Message.conversation_id == conversation.id))
        self.db.execute(delete(Conversation).where(Conversation.id == conversation.id))
        self.db.commit()

        return DeleteConversationResponse(conversation_id=conversation_id, deleted=True)

    def _parse_dify_answer_payload(self, dify_response: dict) -> dict[str, Any]:
        """Parse structured JSON that Dify may return inside `answer`.

        Dify Chatflow/Workflow often returns the final output as a JSON-looking
        string in the top-level `answer` field. The API wrapper does not promote
        nested keys such as `risk_level` to metadata automatically, so we parse
        that string here before mapping it to our stable backend response schema.
        Plain text answers are left untouched and simply return an empty dict.
        """
        raw_answer = dify_response.get("answer")
        if not isinstance(raw_answer, str):
            return {}

        text = raw_answer.strip()
        if not text:
            return {}

        # Some LLM nodes wrap JSON in a markdown fence. Strip the fence so the
        # same parser works for both raw JSON and ```json ... ``` outputs.
        text = self._strip_markdown_fence(self._strip_think_blocks(text))

        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return {}

        return parsed if isinstance(parsed, dict) else {}

    def _extract_answer(self, dify_response: dict, answer_payload: dict[str, Any]) -> str:
        """Return the human-readable answer from Dify's raw or structured output."""
        for key in ("answer", "final_answer", "draft_answer"):
            value = answer_payload.get(key)
            if value:
                return self._clean_final_answer(str(value))

        return self._clean_final_answer(str(dify_response.get("answer") or ""))

    def _clean_final_answer(self, value: str) -> str:
        """Remove model reasoning and extract nested final-answer JSON if present."""
        text = self._strip_markdown_fence(self._strip_think_blocks(value.strip()))

        for _ in range(2):
            payload = self._parse_json_object(text)
            if not payload:
                break

            nested_answer = (
                payload.get("answer")
                or payload.get("final_answer")
                or payload.get("draft_answer")
            )
            if not nested_answer:
                break

            next_text = self._strip_markdown_fence(
                self._strip_think_blocks(str(nested_answer).strip())
            )
            if next_text == text:
                break
            text = next_text

        return text.strip()

    def _strip_think_blocks(self, text: str) -> str:
        return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE).strip()

    def _strip_markdown_fence(self, text: str) -> str:
        fenced_match = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
        return fenced_match.group(1).strip() if fenced_match else text.strip()

    def _parse_json_object(self, text: str) -> dict[str, Any]:
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            return {}

        return parsed if isinstance(parsed, dict) else {}

    def _extract_risk_level(
        self,
        dify_response: dict,
        answer_payload: dict[str, Any] | None = None,
    ) -> str:
        metadata = dify_response.get("metadata") or {}
        answer_payload = answer_payload or {}
        risk_level = (
            metadata.get("risk_level")
            or dify_response.get("risk_level")
            or answer_payload.get("risk_level")
        )
        return str(risk_level or "unknown")

    def _extract_tool_calls(
        self,
        dify_response: dict,
        answer_payload: dict[str, Any],
        question: str,
    ) -> list[AgentToolCall]:
        """Combine Dify metadata tool traces with workflow-declared tool reasons."""
        tool_calls = self.dify_service.extract_tool_calls(dify_response, question)
        structured_tool_calls = answer_payload.get("tool_calls")

        if isinstance(structured_tool_calls, str) and structured_tool_calls.strip():
            tool_calls.append(
                AgentToolCall(
                    tool_name="dify_workflow",
                    reason=structured_tool_calls.strip(),
                    input_summary=question,
                    output_summary=self._extract_answer(dify_response, answer_payload),
                    success=True,
                )
            )

        if isinstance(structured_tool_calls, list):
            for item in structured_tool_calls:
                if isinstance(item, dict):
                    tool_calls.append(
                        AgentToolCall(
                            tool_name=str(item.get("tool_name") or item.get("tool") or "dify_tool"),
                            reason=str(item.get("reason") or "Dify workflow selected this tool."),
                            input_summary=self._string_or_none(
                                item.get("input_summary") or item.get("tool_input")
                            ),
                            output_summary=self._string_or_none(
                                item.get("output_summary") or item.get("observation")
                            ),
                            success=bool(item.get("success", True)),
                        )
                    )

        return tool_calls

    def _string_or_none(self, value: object) -> str | None:
        if value is None:
            return None
        return str(value)

    def _get_or_create_conversation(self, payload: ChatRequest, current_user: User) -> Conversation:
        if self.db is None:
            raise RuntimeError("Database session is required")

        if payload.conversation_id:
            conversation = self.db.get(Conversation, payload.conversation_id)
            if not conversation or conversation.user_id != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="conversation_not_found",
                )
            return conversation

        title = payload.message.strip()[:60]
        conversation = Conversation(user_id=current_user.id, title=title)
        self.db.add(conversation)
        self.db.flush()
        return conversation

    def _save_user_message(self, conversation_id: str, content: str) -> Message:
        if self.db is None:
            raise RuntimeError("Database session is required")

        message = Message(
            conversation_id=conversation_id,
            role="user",
            content=content,
        )
        self.db.add(message)
        self.db.flush()
        return message

    def _conversation_summary(self, conversation: Conversation) -> ConversationSummary:
        return ConversationSummary(
            id=conversation.id,
            title=conversation.title,
            risk_level=conversation.risk_level,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
        )

    def _load_citations_by_message(self, message_ids: list[str]) -> dict[str, list[Citation]]:
        if self.db is None or not message_ids:
            return {}

        rows = self.db.scalars(
            select(CitationModel)
            .where(CitationModel.message_id.in_(message_ids))
            .order_by(CitationModel.created_at.asc())
        ).all()

        grouped: dict[str, list[Citation]] = {}
        for row in rows:
            grouped.setdefault(row.message_id, []).append(
                Citation(
                    title=row.title,
                    source_name=row.source_name,
                    source_url=row.source_url,
                    document_id=row.document_id,
                    segment_id=row.segment_id,
                    quote=row.quote,
                    score=row.score,
                )
            )
        return grouped

    def _load_tool_calls_by_message(self, message_ids: list[str]) -> dict[str, list[AgentToolCall]]:
        if self.db is None or not message_ids:
            return {}

        rows = self.db.scalars(
            select(AgentToolCallModel)
            .where(AgentToolCallModel.message_id.in_(message_ids))
            .order_by(AgentToolCallModel.created_at.asc())
        ).all()

        grouped: dict[str, list[AgentToolCall]] = {}
        for row in rows:
            grouped.setdefault(row.message_id, []).append(
                AgentToolCall(
                    tool_name=row.tool_name,
                    reason=row.reason,
                    input_summary=row.input_summary,
                    output_summary=row.output_summary,
                    success=row.success,
                )
            )
        return grouped
