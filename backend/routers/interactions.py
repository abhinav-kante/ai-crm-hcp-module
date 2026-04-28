"""
Interactions router - CRUD endpoints for HCP interactions.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime
from database import get_db
from models import Interaction, HCP
from schemas import InteractionCreate, InteractionUpdate, InteractionResponse, InteractionWithHCP

router = APIRouter(prefix="/api/interactions", tags=["Interactions"])


@router.get("", response_model=List[InteractionWithHCP])
async def list_interactions(
    hcp_id: Optional[int] = None,
    interaction_type: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """List all interactions with optional filters."""
    query = db.query(Interaction)
    
    if hcp_id:
        query = query.filter(Interaction.hcp_id == hcp_id)
    if interaction_type:
        query = query.filter(Interaction.interaction_type == interaction_type)
    
    interactions = query.order_by(Interaction.created_at.desc()).limit(limit).all()
    
    # Manually attach HCP data
    result = []
    for interaction in interactions:
        hcp = db.query(HCP).filter(HCP.id == interaction.hcp_id).first()
        inter_dict = {
            "id": interaction.id,
            "hcp_id": interaction.hcp_id,
            "interaction_type": interaction.interaction_type,
            "date": interaction.date,
            "time": interaction.time,
            "attendees": interaction.attendees,
            "topics_discussed": interaction.topics_discussed,
            "materials_shared": interaction.materials_shared,
            "samples_distributed": interaction.samples_distributed,
            "sentiment": interaction.sentiment,
            "outcomes": interaction.outcomes,
            "follow_up_actions": interaction.follow_up_actions,
            "ai_summary": interaction.ai_summary,
            "ai_suggested_followups": interaction.ai_suggested_followups,
            "created_at": interaction.created_at,
            "updated_at": interaction.updated_at,
            "hcp": hcp
        }
        result.append(inter_dict)
    
    return result


@router.get("/{interaction_id}", response_model=InteractionWithHCP)
async def get_interaction(interaction_id: int, db: Session = Depends(get_db)):
    """Get a single interaction by ID."""
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    
    hcp = db.query(HCP).filter(HCP.id == interaction.hcp_id).first()
    return {**interaction.__dict__, "hcp": hcp}


@router.post("", response_model=InteractionResponse)
async def create_interaction(data: InteractionCreate, db: Session = Depends(get_db)):
    """Create a new interaction via form submission."""
    # Verify HCP exists
    hcp = db.query(HCP).filter(HCP.id == data.hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=404, detail=f"HCP with id {data.hcp_id} not found")
    
    interaction = Interaction(**data.model_dump())
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


@router.put("/{interaction_id}", response_model=InteractionResponse)
async def update_interaction(interaction_id: int, data: InteractionUpdate, db: Session = Depends(get_db)):
    """Update an existing interaction."""
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            setattr(interaction, field, value)
    
    interaction.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(interaction)
    return interaction


@router.delete("/{interaction_id}")
async def delete_interaction(interaction_id: int, db: Session = Depends(get_db)):
    """Delete an interaction."""
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    
    db.delete(interaction)
    db.commit()
    return {"status": "success", "message": f"Interaction #{interaction_id} deleted."}
