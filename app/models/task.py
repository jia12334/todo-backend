from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field


class TaskBase(SQLModel):
    """Base task fields for create/update operations."""

    title: str = Field(max_length=500)
    description: Optional[str] = Field(default=None, max_length=2000)


class Task(TaskBase, table=True):
    """Task database model."""

    __tablename__ = "task"

    id: Optional[int] = Field(default=None, primary_key=True)
    completed: bool = Field(default=False)
    user_id: str = Field(index=True, nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default=None)


class TaskCreate(TaskBase):
    """Schema for creating a task."""

    pass


class TaskUpdate(SQLModel):
    """Schema for updating a task."""

    title: Optional[str] = Field(default=None, max_length=500)
    description: Optional[str] = Field(default=None, max_length=2000)
    completed: Optional[bool] = None


class TaskRead(TaskBase):
    """Schema for reading a task."""

    id: int
    completed: bool
    user_id: str
    created_at: datetime
    updated_at: Optional[datetime]
