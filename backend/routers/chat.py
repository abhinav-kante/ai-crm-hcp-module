"""
Chat router - Handles AI agent conversations via LangGraph.
"""

import asyncio
import json
import logging

from fastapi import APIRouter, HTTPException
from langchain_core.messages import HumanMessage

from agent.graph import get_agent
from agent.llm import LLMUnavailable, message_text
from schemas import ChatRequest, ChatResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["Chat"])

# Tools whose result is a saved interaction the UI should refresh for.
_INTERACTION_TOOLS = {"log_interaction", "edit_interaction"}


def _history_length(agent, config) -> int:
    """How many messages this conversation already held before this request.

    The checkpointer keeps the whole conversation, so reading every message
    afterwards would repeat each earlier turn's tool calls and interaction
    data in every later reply. Measuring the history first lets us slice off
    exactly what this request added.
    """
    try:
        return len(agent.get_state(config).values.get("messages", []))
    except Exception:  # pragma: no cover - a missing checkpoint is not fatal
        logger.debug("Could not read agent state; reporting the whole turn", exc_info=True)
        return 0


@router.post("", response_model=ChatResponse)
async def chat_with_agent(request: ChatRequest):
    """
    Send a message to the LangGraph AI agent.
    The agent can use tools to log interactions, search HCPs, get insights, etc.
    """
    try:
        agent = get_agent()
    except LLMUnavailable:
        logger.error("Chat request rejected: GROQ_API_KEY is not configured")
        raise HTTPException(
            status_code=503,
            detail=(
                "The AI assistant is not configured yet. Add your Groq API key "
                "to backend/.env and restart the server."
            ),
        )

    config = {"configurable": {"thread_id": request.session_id}}
    history_length = _history_length(agent, config)

    try:
        # The LangGraph agent is synchronous and spends most of its time
        # waiting on Groq. Running it on a worker thread keeps the event loop
        # free, so one slow chat request no longer blocks every other request.
        result = await asyncio.to_thread(
            agent.invoke,
            {"messages": [HumanMessage(content=request.message)]},
            config,
        )
    except Exception:
        # The detail goes to the server log; the user gets a usable message.
        logger.exception("Agent run failed for session %s", request.session_id)
        raise HTTPException(
            status_code=502,
            detail=(
                "The AI assistant could not complete that request. Please try "
                "again in a moment."
            ),
        )

    messages = result["messages"]
    turn = messages[history_length:] or messages[-1:]

    tool_calls_info = []
    interaction_data = None

    for msg in turn:
        if getattr(msg, "tool_calls", None):
            for tc in msg.tool_calls:
                tool_calls_info.append({"tool": tc["name"], "args": tc["args"]})

        if getattr(msg, "name", None) in _INTERACTION_TOOLS:
            try:
                tool_result = json.loads(msg.content)
            except (json.JSONDecodeError, TypeError):
                continue
            if isinstance(tool_result, dict) and tool_result.get("status") == "success":
                interaction_data = tool_result

    reply = message_text(messages[-1].content) or (
        "I processed that, but produced no reply. Please rephrase and try again."
    )

    return ChatResponse(
        reply=reply,
        tool_calls=tool_calls_info or None,
        interaction_data=interaction_data,
    )
