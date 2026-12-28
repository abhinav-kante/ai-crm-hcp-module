"""
Interactions router - CRUD endpoints for HCP interactions.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from typing import Optional, List
from agent.tools import generate_followups, static_followups
from database import get_db
from models import Interaction, HCP, utcnow
from schemas import (
    InteractionCreate,
    InteractionUpdate,
    InteractionWithHCP,
    SuggestionsRequest,
    SuggestionsResponse,
)

router = APIRouter(prefix="/api/interactions", tags=["Interactions"])


@router.get("", response_model=List[InteractionWithHCP])
async def list_interactions(
    hcp_id: Optional[int] = None,
    interaction_type: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """List all interactions with optional filters.

    ``limit`` is capped so a client cannot ask for the whole table at once.
    The HCP of each interaction is eager-loaded, which keeps this to a single
    query instead of one extra SELECT per row.
    """
    query = db.query(Interaction).options(joinedload(Interaction.hcp))

    if hcp_id:
        query = query.filter(Interaction.hcp_id == hcp_id)
    if interaction_type:
        query = query.filter(Interaction.interaction_type == interaction_type)

    return query.order_by(Interaction.created_at.desc()).limit(limit).all()


@router.post("/suggestions", response_model=SuggestionsResponse)
async def suggest_followups_for_draft(
    data: SuggestionsRequest, db: Session = Depends(get_db)
):
    """Suggest follow-up actions for an interaction, saved or still being typed.

    The form uses this to fill its "AI Suggested Follow-ups" chips with
    advice about the interaction actually in front of the rep. Pass an
    ``interaction_id`` for a saved record, or the draft fields for one that
    has not been saved yet.

    Declared before ``/{interaction_id}`` so the literal path wins.
    """
    context = {}

    if data.interaction_id is not None:
        interaction = (
            db.query(Interaction)
            .options(joinedload(Interaction.hcp))
            .filter(Interaction.id == data.interaction_id)
            .first()
        )
        if not interaction:
            raise HTTPException(
                status_code=404, detail=f"Interaction #{data.interaction_id} not found"
            )
        context = {
            "hcp_name": interaction.hcp.name if interaction.hcp else None,
            "hcp_specialty": interaction.hcp.specialty if interaction.hcp else None,
            "interaction_type": interaction.interaction_type,
            "date": interaction.date,
            "topics": interaction.topics_discussed,
            "sentiment": interaction.sentiment,
            "outcomes": interaction.outcomes,
        }
    else:
        hcp = (
            db.query(HCP).filter(HCP.id == data.hcp_id).first()
            if data.hcp_id
            else None
        )
        context = {
            "hcp_name": hcp.name if hcp else None,
            "hcp_specialty": hcp.specialty if hcp else None,
            "interaction_type": data.interaction_type,
            "topics": data.topics_discussed,
            "sentiment": data.sentiment,
            "outcomes": data.outcomes,
        }

    context = {k: v for k, v in context.items() if v}

    if not context.get("topics") and not context.get("outcomes"):
        raise HTTPException(
            status_code=422,
            detail="Add what was discussed, or the outcomes, before asking for suggestions.",
        )

    suggestions = generate_followups(context)
    source = "llm"
    if suggestions is None:
        suggestions = static_followups(context)
        source = "fallback"

    return SuggestionsResponse(suggestions=suggestions, source=source)


@router.get("/{interaction_id}", response_model=InteractionWithHCP)
async def get_interaction(interaction_id: int, db: Session = Depends(get_db)):
    """Get a single interaction by ID."""
    interaction = (
        db.query(Interaction)
        .options(joinedload(Interaction.hcp))
        .filter(Interaction.id == interaction_id)
        .first()
    )
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction


@router.post("", response_model=InteractionWithHCP, status_code=201)
async def create_interaction(data: InteractionCreate, db: Session = Depends(get_db)):
    """Create a new interaction via form submission.

    The response carries the nested HCP so the UI can show the doctor's name
    on the new card straight away instead of falling back to "HCP #id".
    """
    hcp = db.query(HCP).filter(HCP.id == data.hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=404, detail=f"HCP with id {data.hcp_id} not found")

    interaction = Interaction(**data.model_dump())
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


@router.put("/{interaction_id}", response_model=InteractionWithHCP)
async def update_interaction(interaction_id: int, data: InteractionUpdate, db: Session = Depends(get_db)):
    """Update an existing interaction. Only the fields sent are changed."""
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")

    update_data = data.model_dump(exclude_unset=True)

    if "hcp_id" in update_data and update_data["hcp_id"] is not None:
        hcp = db.query(HCP).filter(HCP.id == update_data["hcp_id"]).first()
        if not hcp:
            raise HTTPException(
                status_code=404, detail=f"HCP with id {update_data['hcp_id']} not found"
            )

    for field, value in update_data.items():
        if value is not None:
            setattr(interaction, field, value)

    interaction.updated_at = utcnow()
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
