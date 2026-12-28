"""
SQLAlchemy ORM models for the HCP CRM system.
Defines HCPs, Interactions, and Products tables.
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from database import Base


def utcnow() -> datetime:
    """Naive UTC timestamp. Replaces the deprecated ``datetime.utcnow()``."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class HCP(Base):
    """Healthcare Professional profile."""
    __tablename__ = "hcps"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    specialty = Column(String(100), nullable=False)
    institution = Column(String(200), nullable=True)
    email = Column(String(200), nullable=True)
    phone = Column(String(20), nullable=True)
    territory = Column(String(100), nullable=True)
    tier = Column(String(10), nullable=True)  # Tier 1, 2, 3
    created_at = Column(DateTime, default=utcnow)

    # Relationships
    interactions = relationship("Interaction", back_populates="hcp", cascade="all, delete-orphan")


class Interaction(Base):
    """Logged interaction between a field rep and an HCP."""
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(Integer, ForeignKey("hcps.id"), nullable=False)
    interaction_type = Column(String(50), nullable=False)  # Meeting, Phone Call, Email, etc.
    date = Column(String(20), nullable=False)
    time = Column(String(10), nullable=True)
    attendees = Column(Text, nullable=True)  # JSON string of attendee names
    topics_discussed = Column(Text, nullable=True)
    materials_shared = Column(Text, nullable=True)  # JSON string
    samples_distributed = Column(Text, nullable=True)  # JSON string
    sentiment = Column(String(20), nullable=True)  # Positive, Neutral, Negative
    outcomes = Column(Text, nullable=True)
    follow_up_actions = Column(Text, nullable=True)
    ai_summary = Column(Text, nullable=True)  # AI-generated summary
    ai_suggested_followups = Column(Text, nullable=True)  # JSON string
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    # Relationships
    hcp = relationship("HCP", back_populates="interactions")


class Product(Base):
    """Pharmaceutical product catalog."""
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    category = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)
