from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field


class MessageBase(SQLModel):
    """Base message fields."""
    role: str = Field(max_length=20)
    content: str = Field(max_length=50000)


class Message(MessageBase, table=True):
    """Message database model."""
    __tablename__ = "message"

    id: Optional[int] = Field(default=None, primary_key=True)
    conversation_id: int = Field(foreign_key="conversation.id", index=True, nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class MessageCreate(SQLModel):
    """Schema for creating a message (internal use)."""
    role: str = Field(max_length=20)
    content: str = Field(max_length=50000)
    conversation_id: int


class MessageRead(MessageBase):
    """Schema for reading a message."""
    id: int
    conversation_id: int
    created_at: datetime
