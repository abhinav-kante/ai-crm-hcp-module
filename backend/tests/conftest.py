"""
Shared test fixtures.

Two things are set up before anything from the application is imported:

1. DATABASE_URL points at a throwaway SQLite file in a temporary directory.
   The development database (backend/crm_hcp.db) is never opened by a test.
2. GROQ_API_KEY is set to a dummy value, so code paths that merely check for
   a key behave as if one is configured. No test ever reaches the network:
   every LLM call is mocked.
"""

import os
import tempfile

# --- must happen before importing the app ------------------------------
_TEST_DB_DIR = tempfile.mkdtemp(prefix="crm_hcp_tests_")
_TEST_DB_PATH = os.path.join(_TEST_DB_DIR, "test_crm_hcp.db").replace("\\", "/")

os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH}"
os.environ["GROQ_API_KEY"] = "test-key-not-a-real-credential"
os.environ["GROQ_MODEL"] = "test-model"
# -----------------------------------------------------------------------

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from database import Base, SessionLocal, engine  # noqa: E402
from main import app  # noqa: E402
from models import HCP, Interaction  # noqa: E402

TEST_DB_PATH = _TEST_DB_PATH


@pytest.fixture(autouse=True)
def fresh_database():
    """Give every test an empty, freshly created schema."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db():
    """A session on the test database."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client():
    """A FastAPI test client bound to the test database."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def sample_hcps(db):
    """Three doctors, two of whom share the surname Sharma."""
    hcps = [
        HCP(
            name="Dr. Priya Sharma",
            specialty="Cardiology",
            institution="Apollo Hospitals, Mumbai",
            territory="Mumbai West",
            tier="Tier 1",
        ),
        HCP(
            name="Dr. Rajesh Mehta",
            specialty="Oncology",
            institution="Tata Memorial Hospital",
            territory="Mumbai Central",
            tier="Tier 1",
        ),
        HCP(
            name="Dr. Anil Sharma",
            specialty="Neurology",
            institution="Fortis, Delhi",
            territory="Delhi NCR",
            tier="Tier 2",
        ),
    ]
    db.add_all(hcps)
    db.commit()
    for hcp in hcps:
        db.refresh(hcp)
    return hcps


@pytest.fixture
def sample_interaction(db, sample_hcps):
    """One positive meeting with Dr. Priya Sharma."""
    interaction = Interaction(
        hcp_id=sample_hcps[0].id,
        interaction_type="Meeting",
        date="2026-01-15",
        time="10:30",
        topics_discussed="CardioMax 50mg efficacy in elderly patients",
        sentiment="Positive",
        outcomes="Agreed to trial CardioMax with 20 patients",
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


@pytest.fixture
def no_llm(monkeypatch):
    """Make every LLM call fail, so fallback behaviour is what runs."""
    monkeypatch.setattr("agent.tools.complete", lambda *a, **k: None)
    monkeypatch.setattr("routers.interactions.generate_followups", lambda ctx: None)


@pytest.fixture
def fake_llm(monkeypatch):
    """Return a canned LLM reply to every one-shot completion."""

    replies = {"value": '["Send the Phase III data", "Book a follow-up call"]'}

    def _complete(prompt, **kwargs):
        return replies["value"]

    monkeypatch.setattr("agent.tools.complete", _complete)
    return replies
