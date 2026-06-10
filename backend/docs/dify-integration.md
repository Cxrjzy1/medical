# Dify Integration Guide

This backend uses Dify as the Agent/RAG orchestration layer.

## Dify App Type

Create one Dify app for the medical Q&A backend:

```text
Recommended: Agent or Chatflow
API used by backend: POST /v1/chat-messages
Response mode used now: blocking
Future response mode: streaming
```

The backend keeps the Dify API key on the server. The Vue frontend must never call
Dify directly or store the Dify API key.

Official Dify API references:

```text
Send Chat Message:
https://docs.dify.ai/api-reference

Conversation Messages:
https://docs.dify.ai/api-reference/conversations/list-conversation-messages
```

## Environment

Set these values in `backend/.env`:

```env
DIFY_BASE_URL=http://localhost/v1
DIFY_API_KEY=app-xxxxxxxxxxxxxxxx
LLM_PROVIDER=dify
```

For Docker Compose, the backend container uses:

```env
DIFY_BASE_URL=http://host.docker.internal/v1
```

Use this when Dify is running on the host machine or through another local Docker
stack that exposes Dify on the host.

## Knowledge Base / RAG

In Dify, create a Knowledge Base for medical materials:

```text
1. Medical guidelines
2. Drug instructions
3. Hospital FAQ
4. Disease education documents
5. Examination/report explanation documents
```

Connect the Knowledge Base to the Agent or Chatflow. The Agent must retrieve
knowledge before answering medical questions.

The backend expects Dify RAG evidence under:

```json
{
  "metadata": {
    "retriever_resources": [
      {
        "dataset_name": "Medical Knowledge",
        "document_name": "Hypertension Guide",
        "document_id": "...",
        "segment_id": "...",
        "content": "...",
        "score": 0.91
      }
    ]
  }
}
```

The backend maps that into API `citations`:

```json
{
  "title": "Hypertension Guide",
  "source_name": "Medical Knowledge",
  "document_id": "...",
  "segment_id": "...",
  "quote": "...",
  "score": 0.91
}
```

## Agent Tool Calls

The backend returns tool call explanations in `tool_calls`.

When Dify returns explicit Agent thoughts, the backend reads:

```json
{
  "metadata": {
    "agent_thoughts": [
      {
        "tool": "medical_knowledge_search",
        "thought": "I need to search the medical knowledge base before answering.",
        "tool_input": "...",
        "observation": "..."
      }
    ]
  }
}
```

The backend maps that into:

```json
{
  "tool_name": "medical_knowledge_search",
  "reason": "I need to search the medical knowledge base before answering.",
  "input_summary": "...",
  "output_summary": "...",
  "success": true
}
```

If Dify only returns `retriever_resources` and no explicit `agent_thoughts`, the
backend creates a synthetic tool call:

```json
{
  "tool_name": "knowledge_base_retrieval",
  "reason": "The question requires evidence from the configured medical knowledge base before generating an answer."
}
```

This guarantees the frontend can always explain why the system used RAG evidence.

## Recommended Dify Agent Prompt

Use a system prompt similar to this:

```text
You are a medical health education assistant.

Rules:
- You must use the connected medical knowledge base before answering.
- You must not provide a final diagnosis.
- You must not prescribe, stop, or change medication.
- If the user describes emergency symptoms such as chest pain, breathing difficulty,
  unconsciousness, severe bleeding, stroke-like symptoms, seizures, or suicidal intent,
  tell the user to seek emergency care immediately.
- Answer in clear, patient-friendly language.
- Prefer short sections: possible causes, what to observe, when to seek care, references.
- If evidence is insufficient, say so and suggest consulting a licensed clinician.
- Always keep the answer as health education, not medical diagnosis.
```

## Recommended Tools in Dify

Create or configure these tools/nodes:

```text
medical_knowledge_search
  Why: retrieve evidence from Dify Knowledge Base before answering.

risk_triage
  Why: detect emergency or high-risk symptoms before normal Q&A.

drug_safety_check
  Why: prevent unsafe medication advice.

answer_safety_review
  Why: check final answer for diagnosis, prescription, or unsafe claims.
```

Each tool/node should make its purpose clear in the Agent prompt so Dify's
`agent_thoughts` can explain why it was called.

## Backend Endpoints Using Dify

```text
POST /api/v1/chat/anonymous
  Calls Dify Agent/RAG.
  Does not save history.

POST /api/v1/chat
  Calls Dify Agent/RAG.
  Saves user question, assistant answer, citations, and tool calls to MySQL.
```

## Current Limitations

```text
1. The backend currently uses blocking mode.
2. Streaming SSE will be added later.
3. Refresh tokens are stateless JWTs for now.
4. Tool-call parsing depends on what Dify returns in metadata.
5. Production medical compliance still requires legal, clinical, and security review.
```

