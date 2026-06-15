from fastapi.testclient import TestClient

from app.models.agent_tool_call import AgentToolCall
from app.models.citation import Citation
from app.services.dify_service import DifyService


async def fake_chat_message(
    self: DifyService,
    query: str,
    user: str,
    conversation_id: str | None = None,
) -> dict:
    """Return a Dify-like response with RAG evidence and tool-call metadata."""
    return {
        "conversation_id": conversation_id or "dify-conversation-1",
        "message_id": "dify-message-1",
        "task_id": "dify-task-1",
        "answer": f"Evidence-based answer for: {query}",
        "metadata": {
            "risk_level": "low",
            "retriever_resources": [
                {
                    "dataset_name": "Medical Knowledge",
                    "document_name": "Hypertension Guide",
                    "document_id": "doc-1",
                    "segment_id": "seg-1",
                    "content": "Lifestyle management is part of hypertension care.",
                    "score": 0.91,
                }
            ],
            "agent_thoughts": [
                {
                    "tool": "medical_knowledge_search",
                    "thought": "Search the medical knowledge base before answering.",
                    "tool_input": query,
                    "observation": "Found one relevant evidence snippet.",
                }
            ],
        },
    }


async def fake_structured_answer_message(
    self: DifyService,
    query: str,
    user: str,
    conversation_id: str | None = None,
) -> dict:
    """Return the shape produced by Dify when final JSON is stored in `answer`."""
    return {
        "conversation_id": conversation_id or "dify-conversation-structured",
        "message_id": "dify-message-structured",
        "task_id": "dify-task-structured",
        "answer": (
            '{"answer":"建议先观察症状变化，若胸痛持续或加重请及时就医。",'
            '"risk_level":"low",'
            '"tool_calls":"已调用知识库检索工具，因为用户提出医疗健康问题。",'
            '"safety_reason":"回答未替代医生诊断。"}'
        ),
        "metadata": {},
    }


def register_and_login(client: TestClient) -> dict:
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "chat-user@example.com",
            "password": "very-secret-password",
        },
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"account": "chat-user@example.com", "password": "very-secret-password"},
    )
    return response.json()


def test_anonymous_chat_uses_dify_without_history(
    client: TestClient,
    monkeypatch,
) -> None:
    monkeypatch.setattr(DifyService, "chat_message", fake_chat_message)

    response = client.post(
        "/api/v1/chat/anonymous",
        json={"message": "How should I understand high blood pressure?"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["conversation_id"] is None
    assert (
        "Evidence-based answer for: How should I understand high blood pressure?"
        in body["answer"]
    )
    assert "【建议分诊科室】" in body["answer"]
    assert "【安全提示】" in body["answer"]
    assert body["risk_level"] == "low"
    assert body["department_recommendation"]["primary"] == "全科医学科"
    assert body["medicine_advice"]["type"] == "none"
    assert body["citations"][0]["title"] == "Hypertension Guide"
    assert "tool_calls" not in body

    conversations_response = client.get("/api/v1/chat/conversations")
    assert conversations_response.status_code == 401


def test_anonymous_chat_parses_structured_dify_answer(
    client: TestClient,
    monkeypatch,
) -> None:
    monkeypatch.setattr(DifyService, "chat_message", fake_structured_answer_message)

    response = client.post(
        "/api/v1/chat/anonymous",
        json={"message": "胸痛怎么办？"},
    )

    assert response.status_code == 200
    body = response.json()
    assert "建议先观察症状变化，若胸痛持续或加重请及时就医。" in body["answer"]
    assert "【风险提示】" in body["answer"]
    assert "【建议分诊科室】" in body["answer"]
    assert body["risk_level"] == "low"
    assert body["department_recommendation"]["primary"] == "心内科"
    assert "tool_calls" not in body


def test_authenticated_chat_history_and_delete(
    client: TestClient,
    monkeypatch,
    db_session,
) -> None:
    monkeypatch.setattr(DifyService, "chat_message", fake_chat_message)
    tokens = register_and_login(client)
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    chat_response = client.post(
        "/api/v1/chat",
        json={"message": "What should I know about hypertension?"},
        headers=headers,
    )
    assert chat_response.status_code == 200
    chat_body = chat_response.json()
    conversation_id = chat_body["conversation_id"]
    assert (
        "Evidence-based answer for: What should I know about hypertension?"
        in chat_body["answer"]
    )
    assert "【建议分诊科室】" in chat_body["answer"]
    assert chat_body["department_recommendation"]["primary"] == "全科医学科"
    assert chat_body["citations"][0]["title"] == "Hypertension Guide"
    assert "tool_calls" not in chat_body
    assert db_session.query(Citation).count() == 1
    assert db_session.query(AgentToolCall).count() >= 5

    conversations_response = client.get("/api/v1/chat/conversations", headers=headers)
    assert conversations_response.status_code == 200
    assert conversations_response.json()[0]["id"] == conversation_id

    conversation_response = client.get(
        f"/api/v1/chat/conversations/{conversation_id}",
        headers=headers,
    )
    assert conversation_response.status_code == 200
    assert conversation_response.json()["id"] == conversation_id

    messages_response = client.get(
        f"/api/v1/chat/conversations/{conversation_id}/messages",
        headers=headers,
    )
    assert messages_response.status_code == 200
    messages = messages_response.json()["messages"]
    assert [message["role"] for message in messages] == ["user", "assistant"]
    assert (
        "Evidence-based answer for: What should I know about hypertension?"
        in messages[1]["content"]
    )
    assert "citations" not in messages[1]
    assert "tool_calls" not in messages[1]

    delete_response = client.delete(
        f"/api/v1/chat/conversations/{conversation_id}",
        headers=headers,
    )
    assert delete_response.status_code == 200
    assert delete_response.json()["deleted"] is True

    missing_response = client.get(
        f"/api/v1/chat/conversations/{conversation_id}",
        headers=headers,
    )
    assert missing_response.status_code == 404
