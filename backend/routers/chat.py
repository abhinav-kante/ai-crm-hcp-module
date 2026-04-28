"""
Chat router - Handles AI agent conversations via LangGraph.
"""

from fastapi import APIRouter
from schemas import ChatRequest, ChatResponse
from agent.graph import get_agent
from langchain_core.messages import HumanMessage
import json
import traceback

router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("", response_model=ChatResponse)
async def chat_with_agent(request: ChatRequest):
    """
    Send a message to the LangGraph AI agent.
    The agent can use tools to log interactions, search HCPs, get insights, etc.
    """
    try:
        agent = get_agent()
        
        # Configure with session/thread ID for conversation memory
        config = {"configurable": {"thread_id": request.session_id}}
        
        # Invoke the agent with the user's message
        result = agent.invoke(
            {"messages": [HumanMessage(content=request.message)]},
            config=config
        )
        
        # Extract the final response and any tool calls from the conversation
        messages = result["messages"]
        final_message = messages[-1]
        
        # Collect tool call information from the conversation
        tool_calls_info = []
        interaction_data = None
        
        for msg in messages:
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    tool_calls_info.append({
                        "tool": tc["name"],
                        "args": tc["args"]
                    })
            # Check for tool responses that contain interaction data
            if hasattr(msg, "name") and msg.name in ["log_interaction", "edit_interaction"]:
                try:
                    tool_result = json.loads(msg.content)
                    if tool_result.get("status") == "success":
                        interaction_data = tool_result
                except (json.JSONDecodeError, AttributeError):
                    pass

        return ChatResponse(
            reply=final_message.content,
            tool_calls=tool_calls_info if tool_calls_info else None,
            interaction_data=interaction_data
        )
    
    except Exception as e:
        traceback.print_exc()
        return ChatResponse(
            reply=f"I apologize, but I encountered an error processing your request. Please try again. Error: {str(e)}",
            tool_calls=None,
            interaction_data=None
        )
