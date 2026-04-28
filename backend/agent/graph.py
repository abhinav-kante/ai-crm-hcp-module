"""
LangGraph Agent Graph Definition.
Implements a stateful agent using LangGraph's StateGraph with Groq LLM (gemma2-9b-it).
The agent can use 5 tools to manage HCP interactions in the CRM system.
"""

import os
from typing import Annotated, Literal
from typing_extensions import TypedDict
from dotenv import load_dotenv

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage

from agent.tools import ALL_TOOLS

load_dotenv()

# ---- State Definition ----

class AgentState(TypedDict):
    """State schema for the HCP CRM Agent."""
    messages: Annotated[list, add_messages]


# ---- System Prompt ----

SYSTEM_PROMPT = """You are an AI assistant for a pharmaceutical CRM system designed for field representatives. 
Your role is to help field reps manage their interactions with Healthcare Professionals (HCPs).

You have access to the following tools:
1. **log_interaction** - Log a new interaction with an HCP (meeting, call, email, etc.)
2. **edit_interaction** - Modify an existing logged interaction
3. **suggest_followups** - Get AI-powered follow-up suggestions based on interaction context
4. **get_hcp_insights** - View an HCP's profile, engagement history, and strategic insights
5. **search_hcp** - Search for HCPs by name, specialty, institution, or territory

When a user describes an interaction naturally (e.g., "I met Dr. Sharma today to discuss CardioMax"), you should:
1. Extract the relevant details (HCP name, interaction type, date, topics, sentiment, etc.)
2. Use the appropriate tool to log or manage the interaction
3. Provide a clear confirmation with the logged details
4. Proactively suggest follow-up actions when relevant

For dates, use today's date if not specified. For interaction type, infer from context (e.g., "met" = Meeting, "called" = Phone Call).
For sentiment, infer from the description if not explicitly stated.
Always be professional, concise, and helpful. Format your responses clearly with key details highlighted."""


# ---- Agent Graph Builder ----

def create_agent_graph():
    """Create and compile the LangGraph agent with Groq LLM and tools."""
    
    # Initialize Groq LLM with gemma2-9b-it model
    llm = ChatGroq(
        model="gemma2-9b-it",
        temperature=0.3,
        max_tokens=2048,
        api_key=os.getenv("GROQ_API_KEY"),
    )
    
    # Bind tools to the LLM
    llm_with_tools = llm.bind_tools(ALL_TOOLS)

    # ---- Node Functions ----

    def agent_node(state: AgentState):
        """The agent node: calls the LLM with the current state and system prompt."""
        messages = state["messages"]
        
        # Prepend system message if not already present
        if not messages or not isinstance(messages[0], SystemMessage):
            messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
        
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    # Prebuilt tool execution node
    tool_node = ToolNode(ALL_TOOLS)

    # ---- Routing Logic ----

    def should_continue(state: AgentState) -> Literal["tools", "__end__"]:
        """Determine if the agent should call a tool or end the conversation."""
        messages = state["messages"]
        last_message = messages[-1]
        
        # If the LLM makes tool calls, route to the tools node
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "tools"
        
        # Otherwise, we're done
        return "__end__"

    # ---- Build the Graph ----

    graph_builder = StateGraph(AgentState)

    # Add nodes
    graph_builder.add_node("agent", agent_node)
    graph_builder.add_node("tools", tool_node)

    # Add edges
    graph_builder.add_edge(START, "agent")
    graph_builder.add_conditional_edges("agent", should_continue)
    graph_builder.add_edge("tools", "agent")

    # Compile with memory checkpointer for conversation continuity
    memory = MemorySaver()
    graph = graph_builder.compile(checkpointer=memory)

    return graph


# Singleton agent instance
_agent_graph = None


def get_agent():
    """Get or create the singleton agent graph instance."""
    global _agent_graph
    if _agent_graph is None:
        _agent_graph = create_agent_graph()
    return _agent_graph
