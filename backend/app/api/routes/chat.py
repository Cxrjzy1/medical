from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ConversationMessagesResponse,
    ConversationSummary,
    DeleteConversationResponse,
)
from app.services.chat_service import ChatService

router = APIRouter()


@router.post("/anonymous", response_model=ChatResponse, status_code=status.HTTP_200_OK)
async def anonymous_chat(payload: ChatRequest) -> ChatResponse:
    # Anonymous chat calls Dify Agent/RAG but does not persist the medical question.
    return await ChatService().anonymous_chat(payload)


@router.post("", response_model=ChatResponse, status_code=status.HTTP_200_OK)
async def authenticated_chat(
    payload: ChatRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ChatResponse:
    # Authenticated chat is persisted and can later be shown in the user's history.
    return await ChatService(db).authenticated_chat(payload, current_user)


@router.get("/conversations", response_model=list[ConversationSummary])
async def list_conversations(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[ConversationSummary]:
    # Return only the conversations that belong to the JWT-authenticated user.
    return ChatService(db).list_conversations(current_user)


@router.get("/conversations/{conversation_id}", response_model=ConversationSummary)
async def get_conversation(
    conversation_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ConversationSummary:
    # Return one conversation only after verifying it belongs to the current user.
    return ChatService(db).get_conversation(conversation_id, current_user)


@router.delete("/conversations/{conversation_id}", response_model=DeleteConversationResponse)
async def delete_conversation(
    conversation_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DeleteConversationResponse:
    # Delete only the current user's conversation and all dependent history rows.
    return ChatService(db).delete_conversation(conversation_id, current_user)


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=ConversationMessagesResponse,
)
async def get_conversation_messages(
    conversation_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ConversationMessagesResponse:
    # The service verifies ownership before returning sensitive medical chat history.
    return ChatService(db).get_conversation_messages(conversation_id, current_user)
