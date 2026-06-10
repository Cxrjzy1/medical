# Backend API Reference

Base URL:

```text
http://localhost:8000/api/v1
```

Protected endpoints require:

```http
Authorization: Bearer <access_token>
```

All request and response bodies are JSON.

## Error Shape

FastAPI returns validation and service errors in this general shape:

```json
{
  "detail": "error_code_or_validation_detail"
}
```

Common codes:

```text
401 missing_authorization
401 invalid_token
401 invalid_token_type
401 invalid_credentials
401 user_not_found_or_inactive
404 conversation_not_found
409 account_already_registered
503 dify_api_key_not_configured
```

## Auth

### Register

```http
POST /auth/register
```

Auth: no

Request:

```json
{
  "email": "patient@example.com",
  "phone": "13800138000",
  "password": "very-secret-password",
  "display_name": "Patient"
}
```

Rules:

```text
- email and phone are both optional, but at least one is required.
- password length must be 8-128 characters.
- duplicate email or phone returns 409.
```

Response `201`:

```json
{
  "id": "8b46f6f2-2f2b-41ef-a9bd-59de8651e0ff",
  "email": "patient@example.com",
  "phone": "13800138000",
  "display_name": "Patient",
  "is_active": true,
  "created_at": "2026-06-06T10:00:00"
}
```

### Login

```http
POST /auth/login
```

Auth: no

Request:

```json
{
  "account": "patient@example.com",
  "password": "very-secret-password"
}
```

`account` can be email or phone.

Response `200`:

```json
{
  "access_token": "jwt-access-token",
  "refresh_token": "jwt-refresh-token",
  "token_type": "bearer"
}
```

### Refresh Token

```http
POST /auth/refresh
```

Auth: no

Request:

```json
{
  "refresh_token": "jwt-refresh-token"
}
```

Response `200`:

```json
{
  "access_token": "new-jwt-access-token",
  "refresh_token": "new-jwt-refresh-token",
  "token_type": "bearer"
}
```

Notes:

```text
- Only refresh tokens are accepted.
- Access tokens sent here are rejected with invalid_token_type.
```

## Users

### Current User

```http
GET /users/me
```

Auth: yes

Response `200`:

```json
{
  "id": "8b46f6f2-2f2b-41ef-a9bd-59de8651e0ff",
  "email": "patient@example.com",
  "phone": "13800138000",
  "display_name": "Patient",
  "is_active": true,
  "created_at": "2026-06-06T10:00:00"
}
```

## Chat

### Anonymous Chat

```http
POST /chat/anonymous
```

Auth: no

Behavior:

```text
- Calls Dify Agent/RAG.
- Returns answer, citations, and tool call explanations.
- Does not save conversation or messages to MySQL.
```

Request:

```json
{
  "message": "How should I understand high blood pressure?"
}
```

Response `200`:

```json
{
  "conversation_id": null,
  "answer": "Evidence-based answer...",
  "risk_level": "low",
  "citations": [
    {
      "title": "Hypertension Guide",
      "source_name": "Medical Knowledge",
      "source_url": null,
      "document_id": "doc-1",
      "segment_id": "seg-1",
      "quote": "Lifestyle management is part of hypertension care.",
      "score": 0.91
    }
  ],
  "tool_calls": [
    {
      "tool_name": "medical_knowledge_search",
      "reason": "Search the medical knowledge base before answering.",
      "input_summary": "How should I understand high blood pressure?",
      "output_summary": "Found one relevant evidence snippet.",
      "success": true
    }
  ],
  "safety_notice": "This answer is for general health education only..."
}
```

### Authenticated Chat

```http
POST /chat
```

Auth: yes

Behavior:

```text
- Calls Dify Agent/RAG.
- Saves user message, assistant answer, citations, and tool calls to MySQL.
- If conversation_id is omitted, creates a new conversation.
- If conversation_id is provided, it must belong to the current user.
```

Request for a new conversation:

```json
{
  "message": "What should I know about hypertension?"
}
```

Request for continuing a conversation:

```json
{
  "conversation_id": "local-conversation-id",
  "message": "What symptoms should I watch for?"
}
```

Response: same shape as anonymous chat, but `conversation_id` is the backend
conversation ID.

## Chat History

### List Conversations

```http
GET /chat/conversations
```

Auth: yes

Response `200`:

```json
[
  {
    "id": "local-conversation-id",
    "title": "What should I know about hypertension?",
    "risk_level": "low",
    "created_at": "2026-06-06T10:00:00",
    "updated_at": "2026-06-06T10:05:00"
  }
]
```

### Get Conversation Summary

```http
GET /chat/conversations/{conversation_id}
```

Auth: yes

Response `200`:

```json
{
  "id": "local-conversation-id",
  "title": "What should I know about hypertension?",
  "risk_level": "low",
  "created_at": "2026-06-06T10:00:00",
  "updated_at": "2026-06-06T10:05:00"
}
```

### Get Conversation Messages

```http
GET /chat/conversations/{conversation_id}/messages
```

Auth: yes

Response `200`:

```json
{
  "conversation": {
    "id": "local-conversation-id",
    "title": "What should I know about hypertension?",
    "risk_level": "low",
    "created_at": "2026-06-06T10:00:00",
    "updated_at": "2026-06-06T10:05:00"
  },
  "messages": [
    {
      "id": "message-1",
      "role": "user",
      "content": "What should I know about hypertension?",
      "risk_level": null,
      "citations": [],
      "tool_calls": [],
      "created_at": "2026-06-06T10:00:00"
    },
    {
      "id": "message-2",
      "role": "assistant",
      "content": "Evidence-based answer...",
      "risk_level": "low",
      "citations": [
        {
          "title": "Hypertension Guide",
          "source_name": "Medical Knowledge",
          "source_url": null,
          "document_id": "doc-1",
          "segment_id": "seg-1",
          "quote": "Lifestyle management is part of hypertension care.",
          "score": 0.91
        }
      ],
      "tool_calls": [
        {
          "tool_name": "medical_knowledge_search",
          "reason": "Search the medical knowledge base before answering.",
          "input_summary": "What should I know about hypertension?",
          "output_summary": "Found one relevant evidence snippet.",
          "success": true
        }
      ],
      "created_at": "2026-06-06T10:00:05"
    }
  ]
}
```

### Delete Conversation

```http
DELETE /chat/conversations/{conversation_id}
```

Auth: yes

Behavior:

```text
- Deletes only a conversation owned by the current user.
- Deletes messages, citations, and tool call records for that conversation.
```

Response `200`:

```json
{
  "conversation_id": "local-conversation-id",
  "deleted": true
}
```

## Frontend Flow Suggestions

Anonymous flow:

```text
User opens chat page
-> POST /chat/anonymous
-> Render answer, citations, tool_calls, safety_notice
-> Do not show persistent history
```

Logged-in flow:

```text
POST /auth/login
-> Save access_token and refresh_token
-> POST /chat
-> Save returned conversation_id in frontend route/state
-> GET /chat/conversations for sidebar history
-> GET /chat/conversations/{id}/messages for detail page
```

Token refresh flow:

```text
API returns 401 invalid_token
-> POST /auth/refresh with refresh_token
-> retry original request with new access_token
```

Security notes:

```text
- Never store Dify API keys in Vue.
- Never pass user_id from the frontend for history APIs.
- Treat citations and tool_calls as user-visible audit information.
- Keep safety_notice visible near every AI medical answer.
```

