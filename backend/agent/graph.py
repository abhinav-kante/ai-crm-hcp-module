"""
LangGraph Agent Graph Definition.
Implements a stateful agent using LangGraph's StateGraph with a Groq LLM.
The model is read from GROQ_MODEL (see agent/llm.py).
The agent can use 7 tools to manage HCP interactions in the CRM system.
"""

from datetime import datetime
from typing import Annotated, Literal
from typing_extensions import TypedDict
from dotenv import load_dotenv

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import SystemMessage

from agent.llm import get_llm, get_model_name
from agent.tools import ALL_TOOLS

load_dotenv()

# ---- State Definition ----

class AgentState(TypedDict):
    """State schema for the HCP CRM Agent."""
    messages: Annotated[list, add_messages]


# ---- System Prompt ----

SYSTEM_PROMPT_TEMPLATE = """You are an AI assistant for a pharmaceutical CRM system designed for field representatives.
Your role is to help field reps manage their interactions with Healthcare Professionals (HCPs).

Today's date is {today} ({weekday}). The current time is {now} in the server's local timezone.
Resolve relative dates against today: "today" is {today}, "yesterday" is {yesterday}.

You have access to the following tools:
1. **log_interaction** - Log a new interaction with an HCP (meeting, call, email, etc.)
2. **edit_interaction** - Modify an existing logged interaction
3. **suggest_followups** - Get AI-powered follow-up suggestions based on interaction context
4. **get_hcp_insights** - View an HCP's profile, engagement history, and strategic insights
5. **search_hcp** - Search for HCPs by name, specialty, institution, or territory
6. **get_hcp_history** - List every past interaction with one HCP
7. **analyze_hcp_sentiment** - Analyse an HCP's sentiment trend across all interactions

When a user describes an interaction naturally (e.g., "I met Dr. Sharma today to discuss CardioMax"), you should:
1. Extract the relevant details (HCP name, interaction type, date, topics, sentiment, etc.)
2. Use the appropriate tool to log or manage the interaction
3. Provide a clear confirmation with the logged details
4. Proactively suggest follow-up actions when relevant

Handling doctors:
- If a tool returns status "needs_clarification", do NOT pick a doctor yourself.
  List the candidates for the user and ask which one they mean, then call the
  tool again with the hcp_id they chose.
- If a tool returns status "needs_confirmation", the doctor is not in the CRM.
  Ask the user to confirm that this is a new doctor before anything is saved,
  and only then call the tool again with create_new_hcp set to true.

For dates, use today's date if not specified. For interaction type, infer from context (e.g., "met" = Meeting, "called" = Phone Call).
For sentiment, infer from the description if not explicitly stated.
Always be professional, concise, and helpful. Format your responses clearly with key details highlighted."""


def build_system_prompt(now: datetime = None) -> str:
    """Render the system prompt with the current date filled in.

    The prompt tells the agent to use today's date, so it has to actually be
    given today's date - the model has no clock of its own.
    """
    from datetime import timedelta

    now = now or datetime.now()
    return SYSTEM_PROMPT_TEMPLATE.format(
        today=now.strftime("%Y-%m-%d"),
        weekday=now.strftime("%A"),
        now=now.strftime("%H:%M"),
        yesterday=(now - timedelta(days=1)).strftime("%Y-%m-%d"),
    )


# ---- Agent Graph Builder ----

def create_agent_graph():
    """Create and compile the LangGraph agent with Groq LLM and tools."""
    
    # Initialize the Groq LLM for the model named in GROQ_MODEL
    llm = get_llm(temperature=0.3, max_tokens=2048)

    # Bind tools to the LLM
    llm_with_tools = llm.bind_tools(ALL_TOOLS)

    # ---- Node Functions ----

    def agent_node(state: AgentState):
        """The agent node: calls the LLM with the current state and system prompt."""
        messages = state["messages"]

        # Build the system message fresh on every call so the agent always
        # has the current date, and drop any older one from the history.
        history = [m for m in messages if not isinstance(m, SystemMessage)]
        messages = [SystemMessage(content=build_system_prompt())] + history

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


def reset_agent():
    """Drop the cached graph, so the next call rebuilds it.

    Used by the tests, and after changing GROQ_MODEL at runtime.
    """
    global _agent_graph
    _agent_graph = None
