"""
Tests for the seven LangGraph agent tools.

Every LLM call is mocked. Tools are invoked through LangChain's ``.invoke``
with a dict of arguments, which is how the agent calls them.
"""

import json

import pytest

from agent.tools import (
    _sentiment_trend,
    analyze_hcp_sentiment,
    edit_interaction,
    get_hcp_history,
    get_hcp_insights,
    log_interaction,
    search_hcp,
    suggest_followups,
)
from models import HCP, Interaction


def call(tool, **kwargs):
    """Invoke a LangChain tool and parse its JSON result."""
    return json.loads(tool.invoke(kwargs))


# ---- log_interaction -------------------------------------------------

def test_log_interaction_reuses_the_matching_doctor(db, sample_hcps, no_llm):
    """'Dr. Sharma' is ambiguous here, so an exact name is used instead."""
    result = call(
        log_interaction,
        hcp_name="Dr. Rajesh Mehta",
        interaction_type="Meeting",
        date="2026-03-01",
        topics_discussed="OncoShield data",
        sentiment="Positive",
    )
    assert result["status"] == "success"
    assert db.query(HCP).count() == 3, "no new doctor should have been created"
    assert db.query(Interaction).count() == 1


def test_log_interaction_asks_which_doctor_when_several_match(db, sample_hcps, no_llm):
    result = call(
        log_interaction,
        hcp_name="Dr. Sharma",
        interaction_type="Meeting",
        date="2026-03-01",
        topics_discussed="CardioMax",
    )
    assert result["status"] == "needs_clarification"
    assert len(result["candidates"]) == 2
    assert db.query(Interaction).count() == 0, "nothing may be saved while ambiguous"


def test_log_interaction_asks_before_creating_a_new_doctor(db, sample_hcps, no_llm):
    result = call(
        log_interaction,
        hcp_name="Dr. Unknown Person",
        interaction_type="Email",
        date="2026-03-01",
        topics_discussed="Intro",
    )
    assert result["status"] == "needs_confirmation"
    assert db.query(HCP).count() == 3, "no doctor may be created without confirmation"
    assert db.query(Interaction).count() == 0


def test_log_interaction_creates_the_doctor_once_confirmed(db, sample_hcps, no_llm):
    result = call(
        log_interaction,
        hcp_name="Dr. Unknown Person",
        interaction_type="Email",
        date="2026-03-01",
        topics_discussed="Intro",
        create_new_hcp=True,
    )
    assert result["status"] == "success"
    assert db.query(HCP).count() == 4


def test_log_interaction_accepts_an_explicit_hcp_id(db, sample_hcps, no_llm):
    result = call(
        log_interaction,
        hcp_name="Dr. Sharma",
        hcp_id=sample_hcps[2].id,
        interaction_type="Meeting",
        date="2026-03-01",
        topics_discussed="Follow-up after the clarification",
    )
    assert result["status"] == "success"
    assert db.query(Interaction).one().hcp_id == sample_hcps[2].id


def test_log_interaction_rejects_an_unknown_hcp_id(db, sample_hcps, no_llm):
    result = call(
        log_interaction,
        hcp_name="Anyone",
        hcp_id=4242,
        interaction_type="Meeting",
        date="2026-03-01",
        topics_discussed="x",
    )
    assert result["status"] == "error"


def test_log_interaction_uses_the_llm_summary(db, sample_hcps, monkeypatch):
    monkeypatch.setattr("agent.tools.complete", lambda *a, **k: "A short AI summary.")
    call(
        log_interaction,
        hcp_name="Dr. Rajesh Mehta",
        interaction_type="Meeting",
        date="2026-03-01",
        topics_discussed="OncoShield",
    )
    assert db.query(Interaction).one().ai_summary == "A short AI summary."


def test_log_interaction_summary_falls_back(db, sample_hcps, no_llm):
    call(
        log_interaction,
        hcp_name="Dr. Rajesh Mehta",
        interaction_type="Meeting",
        date="2026-03-01",
        topics_discussed="OncoShield",
    )
    assert "OncoShield" in db.query(Interaction).one().ai_summary


# ---- edit_interaction ------------------------------------------------

def test_edit_interaction_updates_fields(db, sample_interaction):
    result = call(
        edit_interaction, interaction_id=sample_interaction.id, sentiment="Negative"
    )
    assert result["status"] == "success"
    assert result["updated_fields"]["sentiment"]["new"] == "Negative"
    db.expire_all()
    assert db.query(Interaction).one().sentiment == "Negative"


def test_edit_interaction_reports_a_missing_record(db, sample_hcps):
    assert call(edit_interaction, interaction_id=999)["status"] == "error"


def test_edit_interaction_with_nothing_to_change(db, sample_interaction):
    result = call(edit_interaction, interaction_id=sample_interaction.id)
    assert result["status"] == "info"


# ---- suggest_followups -----------------------------------------------

def test_suggest_followups_uses_the_llm(db, sample_interaction, fake_llm):
    result = call(suggest_followups, interaction_id=sample_interaction.id)
    assert result["status"] == "success"
    assert result["source"] == "llm"
    assert result["suggestions"] == ["Send the Phase III data", "Book a follow-up call"]


def test_suggest_followups_falls_back_when_the_llm_fails(db, sample_interaction, no_llm):
    result = call(suggest_followups, interaction_id=sample_interaction.id)
    assert result["source"] == "fallback"
    assert any("momentum" in s for s in result["suggestions"])


def test_suggest_followups_by_name_reads_the_right_sentiment(db, sample_hcps, no_llm):
    """The 'last_sentiment' vs 'sentiment' bug made every answer neutral."""
    db.add(
        Interaction(
            hcp_id=sample_hcps[1].id,
            interaction_type="Meeting",
            date="2026-01-01",
            topics_discussed="Pricing objections",
            sentiment="Negative",
        )
    )
    db.commit()

    result = call(suggest_followups, hcp_name="Dr. Rajesh Mehta")
    assert result["hcp_context"]["sentiment"] == "Negative"
    assert any("concerns" in s for s in result["suggestions"])


def test_suggest_followups_asks_which_doctor(db, sample_hcps, no_llm):
    assert call(suggest_followups, hcp_name="Dr. Sharma")["status"] == "needs_clarification"


def test_suggest_followups_without_context(db, sample_hcps, no_llm):
    assert call(suggest_followups, hcp_name="Dr. Nobody")["status"] == "error"


# ---- get_hcp_insights ------------------------------------------------

def test_get_hcp_insights(db, sample_interaction):
    result = call(get_hcp_insights, hcp_name="Dr. Priya Sharma")
    assert result["status"] == "success"
    assert result["profile"]["specialty"] == "Cardiology"
    assert result["engagement"]["total_interactions"] == 1
    assert result["engagement"]["sentiment_breakdown"]["Positive"] == 1


def test_get_hcp_insights_unknown_doctor(db, sample_hcps):
    assert call(get_hcp_insights, hcp_name="Dr. Nobody")["status"] == "error"


def test_get_hcp_insights_asks_which_doctor(db, sample_hcps):
    assert call(get_hcp_insights, hcp_name="Sharma")["status"] == "needs_clarification"


# ---- search_hcp ------------------------------------------------------

def test_search_hcp_by_name(db, sample_hcps):
    result = call(search_hcp, query="Mehta")
    assert result["status"] == "success"
    assert [r["name"] for r in result["results"]] == ["Dr. Rajesh Mehta"]


def test_search_hcp_by_specialty_and_territory(db, sample_hcps):
    assert len(call(search_hcp, query="Cardiology", search_by="specialty")["results"]) == 1
    assert len(call(search_hcp, query="Delhi", search_by="territory")["results"]) == 1


def test_search_hcp_with_no_results(db, sample_hcps):
    assert call(search_hcp, query="Atlantis")["status"] == "info"


# ---- get_hcp_history -------------------------------------------------

def test_get_hcp_history(db, sample_interaction):
    result = call(get_hcp_history, hcp_name="Dr. Priya Sharma")
    assert result["status"] == "success"
    assert result["total_interactions"] == 1
    assert result["interactions"][0]["topics"] == sample_interaction.topics_discussed


def test_get_hcp_history_is_newest_first_and_capped(db, sample_hcps):
    for day in range(1, 6):
        db.add(
            Interaction(
                hcp_id=sample_hcps[1].id,
                interaction_type="Email",
                date=f"2026-01-0{day}",
                topics_discussed=f"note {day}",
            )
        )
    db.commit()

    result = call(get_hcp_history, hcp_name="Dr. Rajesh Mehta", limit=3)
    assert [i["date"] for i in result["interactions"]] == [
        "2026-01-05",
        "2026-01-04",
        "2026-01-03",
    ]


def test_get_hcp_history_for_a_doctor_with_none(db, sample_hcps):
    result = call(get_hcp_history, hcp_name="Dr. Rajesh Mehta")
    assert result["status"] == "success"
    assert result["interactions"] == []


def test_get_hcp_history_unknown_doctor(db, sample_hcps):
    assert call(get_hcp_history, hcp_name="Dr. Nobody")["status"] == "error"


def test_get_hcp_history_asks_which_doctor(db, sample_hcps):
    assert call(get_hcp_history, hcp_name="Sharma")["status"] == "needs_clarification"


# ---- analyze_hcp_sentiment -------------------------------------------

@pytest.mark.parametrize(
    "sentiments,expected",
    [
        (["Negative", "Negative", "Positive", "Positive"], "improving"),
        (["Positive", "Positive", "Negative", "Negative"], "declining"),
        (["Neutral", "Neutral", "Neutral", "Neutral"], "stable"),
        (["Positive"], "insufficient data"),
        ([], "insufficient data"),
    ],
)
def test_sentiment_trend(sentiments, expected):
    assert _sentiment_trend(sentiments) == expected


def test_analyze_hcp_sentiment(db, sample_hcps, monkeypatch):
    monkeypatch.setattr("agent.tools.complete", lambda *a, **k: "Things are looking up.")
    for day, sentiment in enumerate(["Negative", "Negative", "Positive", "Positive"], 1):
        db.add(
            Interaction(
                hcp_id=sample_hcps[1].id,
                interaction_type="Meeting",
                date=f"2026-01-0{day}",
                topics_discussed="OncoShield",
                sentiment=sentiment,
            )
        )
    db.commit()

    result = call(analyze_hcp_sentiment, hcp_name="Dr. Rajesh Mehta")
    assert result["status"] == "success"
    assert result["trend"] == "improving"
    assert result["sentiment_breakdown"] == {"Positive": 2, "Neutral": 0, "Negative": 2}
    assert result["analysis"] == "Things are looking up."
    assert result["source"] == "llm"


def test_analyze_hcp_sentiment_falls_back(db, sample_interaction, no_llm):
    result = call(analyze_hcp_sentiment, hcp_name="Dr. Priya Sharma")
    assert result["source"] == "fallback"
    assert "Dr. Priya Sharma" in result["analysis"]


def test_analyze_hcp_sentiment_without_interactions(db, sample_hcps, no_llm):
    assert call(analyze_hcp_sentiment, hcp_name="Dr. Rajesh Mehta")["status"] == "info"


def test_analyze_hcp_sentiment_unknown_doctor(db, sample_hcps, no_llm):
    assert call(analyze_hcp_sentiment, hcp_name="Dr. Nobody")["status"] == "error"


def test_analyze_hcp_sentiment_asks_which_doctor(db, sample_hcps, no_llm):
    assert call(analyze_hcp_sentiment, hcp_name="Sharma")["status"] == "needs_clarification"
