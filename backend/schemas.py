"""
Pydantic schemas for request/response validation.

Validation lives here rather than in the routers so the same rules apply to
every caller - the form, the chat agent and the API docs alike.
"""

from datetime import datetime, date as date_type
from typing import Optional, List

from pydantic import BaseModel, ConfigDict, Field, field_validator

# The interaction types the UI offers. Anything else is rejected rather than
# quietly stored, which would make filtering by type unreliable.
INTERACTION_TYPES = ["Meeting", "Phone Call", "Email", "Video Call", "Conference"]
SENTIMENTS = ["Positive", "Neutral", "Negative"]


def _validate_date(value: Optional[str]) -> Optional[str]:
    """Accept only YYYY-MM-DD, and only a real calendar date."""
    if value is None:
        return None
    value = value.strip()
    if not value:
        raise ValueError("date must not be empty")
    try:
        date_type.fromisoformat(value)
    except ValueError:
        raise ValueError(f"date must be in YYYY-MM-DD format, got '{value}'")
    return value


def _validate_time(value: Optional[str]) -> Optional[str]:
    """Accept HH:MM (24-hour), or HH:MM:SS, normalised to HH:MM."""
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    parts = value.split(":")
    if len(parts) not in (2, 3):
        raise ValueError(f"time must be in HH:MM format, got '{value}'")
    try:
        hours, minutes = int(parts[0]), int(parts[1])
    except ValueError:
        raise ValueError(f"time must be in HH:MM format, got '{value}'")
    if not (0 <= hours <= 23 and 0 <= minutes <= 59):
        raise ValueError(f"time must be a real time of day, got '{value}'")
    return f"{hours:02d}:{minutes:02d}"


def _validate_choice(value: Optional[str], allowed: List[str], field: str) -> Optional[str]:
    """Accept one of ``allowed``, ignoring case and surrounding spaces."""
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    for option in allowed:
        if option.lower() == cleaned.lower():
            return option
    raise ValueError(f"{field} must be one of {', '.join(allowed)}; got '{value}'")


# ---- HCP Schemas ----

class HCPBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    specialty: str = Field(min_length=1, max_length=100)
    institution: Optional[str] = Field(default=None, max_length=200)
    email: Optional[str] = Field(default=None, max_length=200)
    phone: Optional[str] = Field(default=None, max_length=20)
    territory: Optional[str] = Field(default=None, max_length=100)
    tier: Optional[str] = Field(default=None, max_length=10)

    @field_validator("name", "specialty")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be blank")
        return value.strip()


class HCPCreate(HCPBase):
    pass


class HCPResponse(HCPBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---- Interaction Schemas ----

class InteractionFields(BaseModel):
    """The shape of an interaction, with no validation.

    Responses use this directly: a row already in the database must always be
    returnable, even if it predates the current rules.
    """

    hcp_id: int
    interaction_type: str
    date: str
    time: Optional[str] = None
    attendees: Optional[str] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[str] = None
    samples_distributed: Optional[str] = None
    sentiment: Optional[str] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None


class InteractionBase(InteractionFields):
    """Incoming interaction data, validated."""

    hcp_id: int = Field(gt=0)

    @field_validator("date")
    @classmethod
    def check_date(cls, value: str) -> str:
        return _validate_date(value)

    @field_validator("time")
    @classmethod
    def check_time(cls, value: Optional[str]) -> Optional[str]:
        return _validate_time(value)

    @field_validator("interaction_type")
    @classmethod
    def check_type(cls, value: str) -> str:
        validated = _validate_choice(value, INTERACTION_TYPES, "interaction_type")
        if validated is None:
            raise ValueError("interaction_type is required")
        return validated

    @field_validator("sentiment")
    @classmethod
    def check_sentiment(cls, value: Optional[str]) -> Optional[str]:
        return _validate_choice(value, SENTIMENTS, "sentiment")


class InteractionCreate(InteractionBase):
    pass


class InteractionUpdate(BaseModel):
    """Every field optional: only what is sent gets changed."""

    hcp_id: Optional[int] = Field(default=None, gt=0)
    interaction_type: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None
    attendees: Optional[str] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[str] = None
    samples_distributed: Optional[str] = None
    sentiment: Optional[str] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None

    @field_validator("date")
    @classmethod
    def check_date(cls, value: Optional[str]) -> Optional[str]:
        return _validate_date(value)

    @field_validator("time")
    @classmethod
    def check_time(cls, value: Optional[str]) -> Optional[str]:
        return _validate_time(value)

    @field_validator("interaction_type")
    @classmethod
    def check_type(cls, value: Optional[str]) -> Optional[str]:
        return _validate_choice(value, INTERACTION_TYPES, "interaction_type")

    @field_validator("sentiment")
    @classmethod
    def check_sentiment(cls, value: Optional[str]) -> Optional[str]:
        return _validate_choice(value, SENTIMENTS, "sentiment")


class InteractionResponse(InteractionFields):
    id: int
    ai_summary: Optional[str] = None
    ai_suggested_followups: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InteractionWithHCP(InteractionResponse):
    hcp: Optional[HCPResponse] = None


# ---- Follow-up Suggestion Schemas ----

class SuggestionsRequest(BaseModel):
    """Ask for follow-up suggestions for a saved interaction or a draft."""

    interaction_id: Optional[int] = Field(default=None, gt=0)
    hcp_id: Optional[int] = Field(default=None, gt=0)
    interaction_type: Optional[str] = None
    topics_discussed: Optional[str] = None
    sentiment: Optional[str] = None
    outcomes: Optional[str] = None


class SuggestionsResponse(BaseModel):
    suggestions: List[str]
    # "llm" when the model generated them, "fallback" when it was unavailable.
    source: str


# ---- Chat Schemas ----

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: Optional[str] = Field(default="default", max_length=100)

    @field_validator("message")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("message must not be empty")
        return value.strip()

    @field_validator("session_id")
    @classmethod
    def session_default(cls, value: Optional[str]) -> str:
        return (value or "default").strip() or "default"


class ChatResponse(BaseModel):
    reply: str
    tool_calls: Optional[List[dict]] = None
    interaction_data: Optional[dict] = None


# ---- Product Schemas ----

class ProductResponse(BaseModel):
    id: int
    name: str
    category: Optional[str] = None
    description: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
