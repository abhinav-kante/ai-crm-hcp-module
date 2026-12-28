"""Tests for the /api/interactions endpoints, including bad input."""

import pytest


def valid_payload(hcp_id=1, **overrides):
    payload = {
        "hcp_id": hcp_id,
        "interaction_type": "Meeting",
        "date": "2026-02-01",
        "time": "09:15",
        "topics_discussed": "GlucoBalance dosing",
        "sentiment": "Positive",
    }
    payload.update(overrides)
    return payload


# ---- create ----------------------------------------------------------

def test_create_interaction_returns_201_and_nested_hcp(client, sample_hcps):
    """The nested HCP is what lets a new card show the doctor's name."""
    response = client.post("/api/interactions", json=valid_payload(sample_hcps[0].id))
    assert response.status_code == 201
    body = response.json()
    assert body["hcp"]["name"] == "Dr. Priya Sharma"
    assert body["id"] > 0


def test_create_rejects_unknown_hcp(client):
    response = client.post("/api/interactions", json=valid_payload(999))
    assert response.status_code == 404


@pytest.mark.parametrize(
    "field,value",
    [
        ("date", "01-02-2026"),
        ("date", "2026-13-45"),
        ("date", ""),
        ("time", "25:00"),
        ("time", "nine o'clock"),
        ("interaction_type", "Lunch"),
        ("sentiment", "Ecstatic"),
        ("hcp_id", 0),
        ("hcp_id", -3),
    ],
)
def test_create_rejects_invalid_field(client, sample_hcps, field, value):
    payload = valid_payload(sample_hcps[0].id)
    payload[field] = value
    response = client.post("/api/interactions", json=payload)
    assert response.status_code == 422, f"{field}={value!r} should be rejected"


def test_create_requires_date_and_type(client, sample_hcps):
    assert client.post("/api/interactions", json={"hcp_id": sample_hcps[0].id}).status_code == 422


def test_values_are_normalised(client, sample_hcps):
    """Case and seconds are tidied up rather than rejected."""
    response = client.post(
        "/api/interactions",
        json=valid_payload(sample_hcps[0].id, sentiment="positive", time="9:05:30"),
    )
    assert response.status_code == 201
    assert response.json()["sentiment"] == "Positive"
    assert response.json()["time"] == "09:05"


# ---- read ------------------------------------------------------------

def test_list_interactions(client, sample_interaction):
    response = client.get("/api/interactions")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["hcp"]["name"] == "Dr. Priya Sharma"


def test_list_filters_by_hcp_and_type(client, sample_interaction, sample_hcps):
    assert len(client.get("/api/interactions", params={"hcp_id": sample_hcps[0].id}).json()) == 1
    assert len(client.get("/api/interactions", params={"hcp_id": sample_hcps[1].id}).json()) == 0
    assert len(client.get("/api/interactions", params={"interaction_type": "Email"}).json()) == 0


@pytest.mark.parametrize("limit", [0, -1, 201, 100000])
def test_list_rejects_out_of_range_limit(client, limit):
    assert client.get("/api/interactions", params={"limit": limit}).status_code == 422


def test_list_accepts_limit_within_range(client, sample_interaction):
    assert client.get("/api/interactions", params={"limit": 1}).status_code == 200


def test_get_one_interaction(client, sample_interaction):
    response = client.get(f"/api/interactions/{sample_interaction.id}")
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == sample_interaction.id
    # SQLAlchemy internals must not leak into the response.
    assert "_sa_instance_state" not in body


def test_get_missing_interaction_is_404(client):
    assert client.get("/api/interactions/4321").status_code == 404


# ---- update ----------------------------------------------------------

def test_update_changes_only_the_fields_sent(client, sample_interaction):
    response = client.put(
        f"/api/interactions/{sample_interaction.id}", json={"sentiment": "Negative"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["sentiment"] == "Negative"
    assert body["topics_discussed"] == sample_interaction.topics_discussed
    assert body["hcp"]["name"] == "Dr. Priya Sharma"


def test_update_rejects_invalid_values(client, sample_interaction):
    url = f"/api/interactions/{sample_interaction.id}"
    assert client.put(url, json={"date": "tomorrow"}).status_code == 422
    assert client.put(url, json={"interaction_type": "Chat"}).status_code == 422
    assert client.put(url, json={"sentiment": "Great"}).status_code == 422


def test_update_rejects_unknown_hcp(client, sample_interaction):
    response = client.put(f"/api/interactions/{sample_interaction.id}", json={"hcp_id": 777})
    assert response.status_code == 404


def test_update_missing_interaction_is_404(client):
    assert client.put("/api/interactions/999", json={"sentiment": "Positive"}).status_code == 404


# ---- delete ----------------------------------------------------------

def test_delete_interaction(client, sample_interaction):
    response = client.delete(f"/api/interactions/{sample_interaction.id}")
    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert client.get(f"/api/interactions/{sample_interaction.id}").status_code == 404


def test_delete_missing_interaction_is_404(client):
    assert client.delete("/api/interactions/999").status_code == 404


# ---- suggestions -----------------------------------------------------

def test_suggestions_for_saved_interaction(client, sample_interaction, monkeypatch):
    monkeypatch.setattr(
        "routers.interactions.generate_followups",
        lambda ctx: [f"Call {ctx['hcp_name']} about {ctx['topics'][:10]}"],
    )
    response = client.post(
        "/api/interactions/suggestions", json={"interaction_id": sample_interaction.id}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "llm"
    assert "Dr. Priya Sharma" in body["suggestions"][0]


def test_suggestions_fall_back_when_llm_unavailable(client, sample_interaction, no_llm):
    response = client.post(
        "/api/interactions/suggestions", json={"interaction_id": sample_interaction.id}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "fallback"
    # The interaction is Positive, so the positive list must be the one used.
    assert any("momentum" in s for s in body["suggestions"])


def test_suggestions_for_an_unsaved_draft(client, sample_hcps, no_llm):
    response = client.post(
        "/api/interactions/suggestions",
        json={
            "hcp_id": sample_hcps[0].id,
            "interaction_type": "Meeting",
            "topics_discussed": "New trial data",
            "sentiment": "Negative",
        },
    )
    assert response.status_code == 200
    assert any("concerns" in s for s in response.json()["suggestions"])


def test_suggestions_need_some_context(client, sample_hcps):
    response = client.post(
        "/api/interactions/suggestions", json={"hcp_id": sample_hcps[0].id}
    )
    assert response.status_code == 422


def test_suggestions_for_missing_interaction_is_404(client):
    response = client.post("/api/interactions/suggestions", json={"interaction_id": 999})
    assert response.status_code == 404
