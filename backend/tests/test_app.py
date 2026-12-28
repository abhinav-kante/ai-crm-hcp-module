"""Tests for the app-level endpoints and configuration helpers."""

import os

from agent.graph import build_system_prompt
from agent.llm import DEFAULT_GROQ_MODEL, get_model_name, is_configured
from database import build_engine_kwargs, is_sqlite
from datetime import datetime

from tests.conftest import TEST_DB_PATH


def test_root(client):
    body = client.get("/").json()
    assert body["status"] == "running"


def test_health_reports_real_configuration(client):
    body = client.get("/api/health").json()
    assert body["status"] == "healthy"
    assert body["database"] == "sqlite"
    assert body["model"] == "test-model"
    assert body["agent_ready"] is True


def test_tests_use_a_separate_database():
    """The development database must never be touched by the suite."""
    assert "test_crm_hcp.db" in TEST_DB_PATH
    assert os.environ["DATABASE_URL"].endswith("test_crm_hcp.db")


# ---- model configuration --------------------------------------------

def test_model_comes_from_the_environment(monkeypatch):
    monkeypatch.setenv("GROQ_MODEL", "some/other-model")
    assert get_model_name() == "some/other-model"


def test_model_falls_back_to_the_default(monkeypatch):
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    assert get_model_name() == DEFAULT_GROQ_MODEL


def test_placeholder_api_key_counts_as_unconfigured(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "your_groq_api_key_here")
    assert is_configured() is False
    monkeypatch.setenv("GROQ_API_KEY", "")
    assert is_configured() is False


# ---- database configuration -----------------------------------------

def test_sqlite_gets_check_same_thread():
    kwargs = build_engine_kwargs("sqlite:///./crm_hcp.db")
    assert kwargs["connect_args"] == {"check_same_thread": False}


def test_mysql_does_not_get_check_same_thread():
    """Passing check_same_thread to MySQL is what used to break it."""
    kwargs = build_engine_kwargs("mysql+pymysql://user:pw@localhost:3306/crm_hcp")
    assert "connect_args" not in kwargs
    assert kwargs["pool_pre_ping"] is True


def test_is_sqlite():
    assert is_sqlite("sqlite:///./x.db") is True
    assert is_sqlite("mysql+pymysql://u:p@h/db") is False


# ---- system prompt ---------------------------------------------------

def test_system_prompt_contains_the_current_date():
    """The agent is told to use today's date, so it must be given it."""
    now = datetime(2026, 3, 14, 9, 30)
    prompt = build_system_prompt(now)
    assert "2026-03-14" in prompt
    assert "2026-03-13" in prompt  # yesterday
    assert "Saturday" in prompt
    assert "09:30" in prompt


def test_system_prompt_lists_every_tool():
    prompt = build_system_prompt()
    for tool in [
        "log_interaction",
        "edit_interaction",
        "suggest_followups",
        "get_hcp_insights",
        "search_hcp",
        "get_hcp_history",
        "analyze_hcp_sentiment",
    ]:
        assert tool in prompt
