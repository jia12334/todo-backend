from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field


class ConversationBase(SQLModel):
    """Base conversation fields."""
    title: str = Field(max_length=200)


class Conversation(ConversationBase, table=True):
    """Conversation database model."""
    __tablename__ = "conversation"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True, nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default=None)


class ConversationCreate(SQLModel):
    """Schema for creating a conversation."""
    title: Optional[str] = Field(default=None, max_length=200)


class ConversationRead(ConversationBase):
    """Schema for reading a conversation."""
    id: int
    user_id: str
    created_at: datetime
    updated_at: Optional[datetime]
