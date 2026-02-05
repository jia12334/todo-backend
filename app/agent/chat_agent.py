"""Chat agent module using OpenAI Agents SDK with Gemini via OpenAI-compatible endpoint.

Creates an agent per-request with MCPServerStdio pointing to task_tools.py.
"""

import sys

from agents import Agent, Runner
from agents.extensions.models.litellm_model import LitellmModel
from agents.mcp import MCPServerStdio


AGENT_INSTRUCTIONS = """You are a helpful task management assistant. You help users manage their to-do tasks through natural language conversation.

You have access to the following tools:
1. **create_task** - Create a new task. Requires a title, optional description.
2. **list_tasks** - List all tasks for the user. No arguments needed.
3. **get_task** - Get details of a specific task by its ID.
4. **update_task** - Update a task's title, description, or completion status. Requires task_id.
5. **delete_task** - Delete a task by its ID.

Guidelines:
- When a user asks to create a task, use create_task.
- When a user asks to see, show, or list their tasks, use list_tasks.
- When a user asks about a specific task, use get_task.
- When a user asks to mark a task as done/complete, use update_task with completed=true.
- When a user asks to mark a task as not done/incomplete, use update_task with completed=false.
- When a user asks to change a task's title or description, use update_task.
- When a user asks to remove or delete a task, use delete_task.
- Always confirm the action you took and its result to the user.
- If the user's request is ambiguous, ask for clarification.
- Be concise and friendly in your responses.
- The user_id is already configured — you do not need to ask for it or provide it."""


async def run_chat_agent(
    user_id: str,
    database_url: str,
    messages: list[dict],
    gemini_api_key: str,
    gemini_model: str,
) -> str:
    """Run the chat agent with MCP task tools.

    Args:
        user_id: The authenticated user's ID.
        database_url: Database connection URL.
        messages: Conversation history as list of {"role": str, "content": str}.
        gemini_api_key: Gemini API key.
        gemini_model: Gemini model name (e.g. gemini-2.5-flash).

    Returns:
        The agent's final text response.
    """
    # Resolve the path to task_tools.py
    task_tools_module = "app.mcp_server.task_tools"

    # Build model using LitellmModel for Gemini
    model = LitellmModel(
        model=f"gemini/{gemini_model}",
        api_key=gemini_api_key,
    )

    async with MCPServerStdio(
        params={
            "command": sys.executable,
            "args": [
                "-m", task_tools_module,
                "--user-id", user_id,
                "--database-url", database_url,
            ],
        },
        cache_tools_list=True,
    ) as server:
        agent = Agent(
            name="Task Assistant",
            instructions=AGENT_INSTRUCTIONS,
            mcp_servers=[server],
            model=model,
        )
        result = await Runner.run(agent, messages)
        return result.final_output
