"""
Tests for POST /api/chat.

The LangGraph agent is replaced with a stub, so these tests cover the
endpoint's own behaviour - error codes, and reporting only the current
turn - without calling Groq.
"""

import json

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

import routers.chat as chat_router
from agent.llm import LLMUnavailable


class StubState:
    def __init__(self, messages):
        self.values = {"messages": messages}


class StubAgent:
    """Stands in for the compiled LangGraph graph.

    ``history`` is what the checkpointer already held; ``produces`` is what
    this turn adds. invoke() returns both, exactly as LangGraph does.
    """

    def __init__(self, history=None, produces=None, error=None):
        self.history = history or []
        self.produces = produces or [AIMessage(content="Done.")]
        self.error = error

    def get_state(self, config):
        return StubState(self.history)

    def invoke(self, payload, config):
        if self.error:
            raise self.error
        return {"messages": self.history + payload["messages"] + self.produces}


def use_agent(monkeypatch, agent):
    monkeypatch.setattr(chat_router, "get_agent", lambda: agent)


def tool_message(name, payload):
    return ToolMessage(content=json.dumps(payload), name=name, tool_call_id="call_1")


def ai_with_tool_call(name, args):
    return AIMessage(
        content="",
        tool_calls=[{"name": name, "args": args, "id": "call_1", "type": "tool_call"}],
    )


# ---- happy path ------------------------------------------------------

def test_chat_returns_the_reply(client, monkeypatch):
    use_agent(monkeypatch, StubAgent(produces=[AIMessage(content="Hello there.")]))
    response = client.post("/api/chat", json={"message": "hi", "session_id": "s1"})
    assert response.status_code == 200
    assert response.json()["reply"] == "Hello there."


def test_chat_reports_tool_calls_and_interaction_data(client, monkeypatch):
    use_agent(
        monkeypatch,
        StubAgent(
            produces=[
                ai_with_tool_call("log_interaction", {"hcp_name": "Dr. Priya Sharma"}),
                tool_message("log_interaction", {"status": "success", "interaction_id": 7}),
                AIMessage(content="Logged."),
            ]
        ),
    )
    body = client.post("/api/chat", json={"message": "log it"}).json()
    assert [t["tool"] for t in body["tool_calls"]] == ["log_interaction"]
    assert body["interaction_data"]["interaction_id"] == 7


def test_chat_ignores_unsuccessful_tool_results(client, monkeypatch):
    use_agent(
        monkeypatch,
        StubAgent(
            produces=[
                ai_with_tool_call("log_interaction", {"hcp_name": "Dr. Sharma"}),
                tool_message("log_interaction", {"status": "needs_clarification"}),
                AIMessage(content="Which Dr. Sharma?"),
            ]
        ),
    )
    assert client.post("/api/chat", json={"message": "log it"}).json()["interaction_data"] is None


def test_chat_only_reports_the_current_turn(client, monkeypatch):
    """An earlier turn's tool calls must not be repeated in this reply."""
    history = [
        HumanMessage(content="log yesterday's meeting"),
        ai_with_tool_call("log_interaction", {"hcp_name": "Dr. Priya Sharma"}),
        tool_message("log_interaction", {"status": "success", "interaction_id": 1}),
        AIMessage(content="Logged."),
    ]
    use_agent(
        monkeypatch,
        StubAgent(history=history, produces=[AIMessage(content="You're welcome.")]),
    )

    body = client.post("/api/chat", json={"message": "thanks", "session_id": "s2"}).json()
    assert body["reply"] == "You're welcome."
    assert body["tool_calls"] is None
    assert body["interaction_data"] is None


def test_chat_handles_structured_content_blocks(client, monkeypatch):
    """Some models answer with content blocks rather than a plain string."""
    use_agent(
        monkeypatch,
        StubAgent(produces=[AIMessage(content=[{"type": "text", "text": "Block reply."}])]),
    )
    assert client.post("/api/chat", json={"message": "hi"}).json()["reply"] == "Block reply."


# ---- errors ----------------------------------------------------------

def test_chat_without_an_api_key_is_503(client, monkeypatch):
    def boom():
        raise LLMUnavailable("no key")

    monkeypatch.setattr(chat_router, "get_agent", boom)
    response = client.post("/api/chat", json={"message": "hi"})
    assert response.status_code == 503
    assert "Groq API key" in response.json()["detail"]


def test_chat_agent_failure_is_502_without_leaking_the_error(client, monkeypatch):
    use_agent(monkeypatch, StubAgent(error=RuntimeError("model_decommissioned: secret detail")))
    response = client.post("/api/chat", json={"message": "hi"})
    assert response.status_code == 502
    assert "secret detail" not in response.json()["detail"]


@pytest.mark.parametrize("message", ["", "   "])
def test_chat_rejects_an_empty_message(client, message):
    assert client.post("/api/chat", json={"message": message}).status_code == 422


def test_chat_rejects_an_overlong_message(client):
    assert client.post("/api/chat", json={"message": "x" * 4001}).status_code == 422


def test_chat_requires_a_message_field(client):
    assert client.post("/api/chat", json={}).status_code == 422
