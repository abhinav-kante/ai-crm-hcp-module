"""Tests for the /api/hcps endpoints."""


def test_list_hcps_empty(client):
    response = client.get("/api/hcps")
    assert response.status_code == 200
    assert response.json() == []


def test_list_hcps(client, sample_hcps):
    response = client.get("/api/hcps")
    assert response.status_code == 200
    names = [h["name"] for h in response.json()]
    assert names == sorted(names)
    assert "Dr. Priya Sharma" in names


def test_search_by_name(client, sample_hcps):
    response = client.get("/api/hcps", params={"search": "mehta"})
    assert response.status_code == 200
    assert [h["name"] for h in response.json()] == ["Dr. Rajesh Mehta"]


def test_filter_by_specialty_and_territory(client, sample_hcps):
    assert len(client.get("/api/hcps", params={"specialty": "Cardio"}).json()) == 1
    assert len(client.get("/api/hcps", params={"territory": "Delhi"}).json()) == 1


def test_search_with_no_matches(client, sample_hcps):
    assert client.get("/api/hcps", params={"search": "zzzz"}).json() == []


def test_get_hcp_by_id(client, sample_hcps):
    response = client.get(f"/api/hcps/{sample_hcps[0].id}")
    assert response.status_code == 200
    assert response.json()["name"] == "Dr. Priya Sharma"


def test_get_missing_hcp_is_404(client):
    assert client.get("/api/hcps/9999").status_code == 404


def test_create_hcp(client):
    response = client.post(
        "/api/hcps",
        json={"name": "Dr. New Doctor", "specialty": "Dermatology"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Dr. New Doctor"
    assert body["id"] > 0


def test_create_hcp_rejects_duplicate_name(client, sample_hcps):
    response = client.post(
        "/api/hcps", json={"name": "Dr. Priya Sharma", "specialty": "Cardiology"}
    )
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"]


def test_create_hcp_rejects_blank_name(client):
    response = client.post("/api/hcps", json={"name": "   ", "specialty": "Cardiology"})
    assert response.status_code == 422


def test_create_hcp_requires_specialty(client):
    response = client.post("/api/hcps", json={"name": "Dr. Someone"})
    assert response.status_code == 422
