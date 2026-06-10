import httpx
from fastapi import HTTPException, status

from app.core.config import settings
from app.schemas.chat import AgentToolCall, Citation


class DifyService:
    async def chat_message(self, query: str, user: str, conversation_id: str | None = None) -> dict:
        if not settings.dify_api_key:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="dify_api_key_not_configured",
            )

        headers = {"Authorization": f"Bearer {settings.dify_api_key}"}
        payload = {
            "inputs": {},
            "query": query,
            "response_mode": "blocking",
            "conversation_id": conversation_id or "",
            "user": user,
        }

        try:
            async with httpx.AsyncClient(
                base_url=settings.dify_base_url,
                timeout=settings.dify_timeout_seconds,
            ) as client:
                response = await client.post("/chat-messages", json=payload, headers=headers)
                response.raise_for_status()
                return response.json()
        except httpx.TimeoutException as exc:
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="dify_request_timeout",
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={
                    "code": "dify_bad_response",
                    "status_code": exc.response.status_code,
                },
            ) from exc
        except httpx.RequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="dify_request_failed",
            ) from exc

    def extract_citations(self, dify_response: dict) -> list[Citation]:
        """Extract RAG evidence returned by Dify Knowledge Base.

        Dify commonly returns knowledge hits under `metadata.retriever_resources`.
        We keep the parser tolerant because different Dify apps/workflows may expose
        slightly different field names for document title, segment content, and score.
        """
        metadata = dify_response.get("metadata") or {}
        resources = metadata.get("retriever_resources") or []

        citations: list[Citation] = []
        for resource in resources:
            citations.append(
                Citation(
                    title=str(
                        resource.get("document_name")
                        or resource.get("dataset_name")
                        or resource.get("title")
                        or "Dify Knowledge Base"
                    ),
                    source_name=resource.get("dataset_name") or "Dify Knowledge Base",
                    source_url=resource.get("url"),
                    document_id=self._string_or_none(resource.get("document_id")),
                    segment_id=self._string_or_none(resource.get("segment_id")),
                    quote=resource.get("content") or resource.get("segment_content"),
                    score=self._float_or_none(resource.get("score")),
                )
            )

        return citations

    def extract_tool_calls(self, dify_response: dict, question: str) -> list[AgentToolCall]:
        """Normalize Dify Agent tool usage for audit-friendly API responses.

        If Dify returns explicit tool traces, we expose them. If it only returns RAG
        resources, we still create one `knowledge_base_retrieval` tool call so the
        frontend can explain why the agent searched the medical knowledge base.
        """
        metadata = dify_response.get("metadata") or {}
        agent_thoughts = metadata.get("agent_thoughts") or []
        tool_calls: list[AgentToolCall] = []

        for thought in agent_thoughts:
            tool_name = thought.get("tool") or thought.get("tool_name")
            if not tool_name:
                continue

            tool_calls.append(
                AgentToolCall(
                    tool_name=str(tool_name),
                    reason=(
                        thought.get("thought")
                        or "The agent selected this tool to complete the medical question."
                    ),
                    input_summary=self._truncate(thought.get("tool_input")),
                    output_summary=self._truncate(thought.get("observation")),
                    success=True,
                )
            )

        if not tool_calls and metadata.get("retriever_resources"):
            tool_calls.append(
                AgentToolCall(
                    tool_name="knowledge_base_retrieval",
                    reason=(
                        "The question requires evidence from the configured medical "
                        "knowledge base before generating an answer."
                    ),
                    input_summary=question,
                    output_summary=(
                        f"Retrieved {len(metadata.get('retriever_resources') or [])} "
                        "knowledge snippets from Dify."
                    ),
                    success=True,
                )
            )

        return tool_calls

    def _string_or_none(self, value: object) -> str | None:
        if value is None:
            return None
        return str(value)

    def _float_or_none(self, value: object) -> float | None:
        try:
            return None if value is None else float(value)
        except (TypeError, ValueError):
            return None

    def _truncate(self, value: object, limit: int = 500) -> str | None:
        if value is None:
            return None
        text = str(value)
        return text if len(text) <= limit else f"{text[:limit]}..."
