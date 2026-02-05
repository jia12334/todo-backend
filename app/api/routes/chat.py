"""Chat and conversation API routes."""

import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, field_validator
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.api.deps import get_session, get_current_user
from app.core.auth import CurrentUser
from app.core.config import get_settings
from app.models.conversation import Conversation, ConversationRead
from app.models.message import Message, MessageRead
from app.agent.chat_agent import run_chat_agent

logger = logging.getLogger(__name__)

router = APIRouter(tags=["chat"])


# --- Schemas ---

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[int] = None

    @field_validator("message")
    @classmethod
    def message_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Message must not be empty or whitespace-only")
        return v


class ChatResponse(BaseModel):
    response: str
    conversation_id: int
    message_id: int


# --- Endpoints ---

@router.post("/api/chat", response_model=ChatResponse)
async def send_chat_message(
    body: ChatRequest,
    session: AsyncSession = Depends(get_session),
    current_user: CurrentUser = Depends(get_current_user),
) -> ChatResponse:
    """Send a chat message and receive an AI response."""
    settings = get_settings()

    # Validate conversation ownership if conversation_id provided
    conversation: Optional[Conversation] = None
    if body.conversation_id is not None:
        stmt = select(Conversation).where(
            Conversation.id == body.conversation_id,
            Conversation.user_id == current_user.id,
        )
        result = await session.execute(stmt)
        conversation = result.scalar_one_or_none()
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )

    # Create new conversation if none provided
    if conversation is None:
        title = body.message.strip()[:50]
        conversation = Conversation(
            title=title,
            user_id=current_user.id,
        )
        session.add(conversation)
        await session.commit()
        await session.refresh(conversation)

    # Load last 50 messages as history
    history_stmt = (
        select(Message)
        .where(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.asc())
        .limit(50)
    )
    history_result = await session.execute(history_stmt)
    history_messages = history_result.scalars().all()

    messages = [{"role": m.role, "content": m.content} for m in history_messages]
    messages.append({"role": "user", "content": body.message})

    # Call the AI agent
    try:
        db_url = settings.database_url
        agent_response = await run_chat_agent(
            user_id=current_user.id,
            database_url=db_url,
            messages=messages,
            gemini_api_key=settings.gemini_api_key,
            gemini_model=settings.gemini_model,
        )
    except Exception as e:
        logger.error("AI agent error: %s", str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service is temporarily unavailable. Please try again later.",
        )

    # Persist user message
    user_msg = Message(
        role="user",
        content=body.message,
        conversation_id=conversation.id,
    )
    session.add(user_msg)

    # Persist assistant message
    assistant_msg = Message(
        role="assistant",
        content=agent_response,
        conversation_id=conversation.id,
    )
    session.add(assistant_msg)

    # Update conversation timestamp
    conversation.updated_at = datetime.utcnow()
    session.add(conversation)

    await session.commit()
    await session.refresh(assistant_msg)

    return ChatResponse(
        response=agent_response,
        conversation_id=conversation.id,
        message_id=assistant_msg.id,
    )


@router.get("/api/conversations", response_model=list[ConversationRead])
async def list_conversations(
    session: AsyncSession = Depends(get_session),
    current_user: CurrentUser = Depends(get_current_user),
) -> list[Conversation]:
    """List all conversations for the current user."""
    stmt = (
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
    )
    result = await session.execute(stmt)
    return result.scalars().all()


@router.get("/api/conversations/{conversation_id}/messages", response_model=list[MessageRead])
async def get_conversation_messages(
    conversation_id: int,
    session: AsyncSession = Depends(get_session),
    current_user: CurrentUser = Depends(get_current_user),
) -> list[Message]:
    """Get all messages for a conversation."""
    # Verify conversation ownership
    conv_stmt = select(Conversation).where(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id,
    )
    conv_result = await session.execute(conv_stmt)
    conversation = conv_result.scalar_one_or_none()
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    # Load messages
    msg_stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
    )
    msg_result = await session.execute(msg_stmt)
    return msg_result.scalars().all()


@router.delete(
    "/api/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_conversation(
    conversation_id: int,
    session: AsyncSession = Depends(get_session),
    current_user: CurrentUser = Depends(get_current_user),
) -> None:
    """Delete a conversation and all its messages."""
    # Verify conversation ownership
    conv_stmt = select(Conversation).where(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id,
    )
    conv_result = await session.execute(conv_stmt)
    conversation = conv_result.scalar_one_or_none()
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    # Delete all messages for this conversation
    msg_stmt = select(Message).where(Message.conversation_id == conversation_id)
    msg_result = await session.execute(msg_stmt)
    messages = msg_result.scalars().all()
    for msg in messages:
        await session.delete(msg)

    # Delete the conversation
    await session.delete(conversation)
    await session.commit()
