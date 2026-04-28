"""
HCPs router - Endpoints for managing Healthcare Professional profiles.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import Optional, List
from database import get_db
from models import HCP, Interaction
from schemas import HCPResponse

router = APIRouter(prefix="/api/hcps", tags=["HCPs"])


@router.get("", response_model=List[HCPResponse])
async def list_hcps(
    search: Optional[str] = None,
    specialty: Optional[str] = None,
    territory: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List/search HCPs with optional filters."""
    query = db.query(HCP)
    
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                HCP.name.ilike(search_term),
                HCP.specialty.ilike(search_term),
                HCP.institution.ilike(search_term),
            )
        )
    
    if specialty:
        query = query.filter(HCP.specialty.ilike(f"%{specialty}%"))
    
    if territory:
        query = query.filter(HCP.territory.ilike(f"%{territory}%"))
    
    return query.order_by(HCP.name).all()


@router.get("/{hcp_id}", response_model=HCPResponse)
async def get_hcp(hcp_id: int, db: Session = Depends(get_db)):
    """Get a single HCP by ID."""
    hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")
    return hcp
