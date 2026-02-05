"""MCP server with task management tools for the AI chat agent.

Runs as a subprocess via stdio transport. Accepts --user-id and --database-url
CLI arguments to scope all operations to a specific user.
"""

import argparse
import sys
from datetime import datetime

from mcp.server.fastmcp import FastMCP
from sqlmodel import SQLModel, Field, Session, create_engine, select
from typing import Optional


# Local Task model for sync DB operations in the subprocess
class Task(SQLModel, table=True):
    __tablename__ = "task"

    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = Field(max_length=500)
    description: Optional[str] = Field(default=None, max_length=2000)
    completed: bool = Field(default=False)
    user_id: str = Field(index=True, nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default=None)


# Parse CLI args before creating the MCP server
parser = argparse.ArgumentParser(description="MCP Task Tools Server")
parser.add_argument("--user-id", required=True, help="User ID for scoping operations")
parser.add_argument("--database-url", required=True, help="PostgreSQL database URL")
args, _ = parser.parse_known_args()

USER_ID = args.user_id

# Convert async URL to sync if needed
db_url = args.database_url
if db_url.startswith("postgresql+asyncpg://"):
    db_url = db_url.replace("postgresql+asyncpg://", "postgresql://")

engine = create_engine(db_url)

mcp = FastMCP("task-manager")


@mcp.tool()
def create_task(title: str, description: str = "") -> str:
    """Create a new task for the user.

    Args:
        title: The task title (required)
        description: Optional task description
    """
    task = Task(
        title=title,
        description=description if description else None,
        user_id=USER_ID,
    )
    with Session(engine) as session:
        session.add(task)
        session.commit()
        session.refresh(task)
        return f"Created task '{task.title}' (ID: {task.id})"


@mcp.tool()
def list_tasks() -> str:
    """List all tasks for the user."""
    with Session(engine) as session:
        statement = select(Task).where(Task.user_id == USER_ID).order_by(Task.created_at.desc())
        tasks = session.exec(statement).all()
        if not tasks:
            return "No tasks found."
        lines = []
        for t in tasks:
            status = "done" if t.completed else "pending"
            desc = f" - {t.description}" if t.description else ""
            lines.append(f"- [{status}] (ID: {t.id}) {t.title}{desc}")
        return "\n".join(lines)


@mcp.tool()
def get_task(task_id: int) -> str:
    """Get details of a specific task by ID.

    Args:
        task_id: The task ID to retrieve
    """
    with Session(engine) as session:
        statement = select(Task).where(Task.id == task_id, Task.user_id == USER_ID)
        task = session.exec(statement).first()
        if not task:
            return "Task not found."
        status = "done" if task.completed else "pending"
        desc = f"\nDescription: {task.description}" if task.description else ""
        return f"Task (ID: {task.id}): {task.title}\nStatus: {status}{desc}\nCreated: {task.created_at}"


@mcp.tool()
def update_task(task_id: int, title: str = "", description: str = "", completed: bool = None) -> str:
    """Update an existing task.

    Args:
        task_id: The task ID to update
        title: New title (leave empty to keep current)
        description: New description (leave empty to keep current)
        completed: Set to true to mark done, false to mark pending
    """
    with Session(engine) as session:
        statement = select(Task).where(Task.id == task_id, Task.user_id == USER_ID)
        task = session.exec(statement).first()
        if not task:
            return "Task not found."
        if title:
            task.title = title
        if description:
            task.description = description
        if completed is not None:
            task.completed = completed
        task.updated_at = datetime.utcnow()
        session.add(task)
        session.commit()
        session.refresh(task)
        status = "done" if task.completed else "pending"
        return f"Updated task '{task.title}' (ID: {task.id}). Status: {status}"


@mcp.tool()
def delete_task(task_id: int) -> str:
    """Delete a task by ID.

    Args:
        task_id: The task ID to delete
    """
    with Session(engine) as session:
        statement = select(Task).where(Task.id == task_id, Task.user_id == USER_ID)
        task = session.exec(statement).first()
        if not task:
            return "Task not found."
        task_title = task.title
        session.delete(task)
        session.commit()
        return f"Deleted task '{task_title}' (ID: {task_id})"


if __name__ == "__main__":
    mcp.run(transport="stdio")
