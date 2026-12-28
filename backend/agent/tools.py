"""
LangGraph Agent Tools for HCP CRM System.
Defines 5 tools used by the AI agent for managing HCP interactions:
1. log_interaction - Log a new HCP interaction
2. edit_interaction - Edit an existing interaction
3. suggest_followups - Get AI-powered follow-up suggestions
4. get_hcp_insights - Get HCP profile and interaction history insights
5. search_hcp - Search HCPs by name, specialty, or institution
"""

import json
from datetime import datetime, timezone
from typing import Optional
from langchain_core.tools import tool
from sqlalchemy import or_
from database import SessionLocal
from models import HCP, Interaction, Product
from agent.hcp_matching import describe_hcp, find_hcps_by_name


def get_db_session():
    """Get a fresh database session for tool usage."""
    return SessionLocal()


def _utcnow():
    """Current UTC time, without the deprecated ``datetime.utcnow()``."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


@tool
def log_interaction(
    hcp_name: str,
    interaction_type: str,
    date: str,
    topics_discussed: str,
    sentiment: Optional[str] = "Neutral",
    time: Optional[str] = None,
    attendees: Optional[str] = None,
    materials_shared: Optional[str] = None,
    samples_distributed: Optional[str] = None,
    outcomes: Optional[str] = None,
    follow_up_actions: Optional[str] = None,
    hcp_id: Optional[int] = None,
    create_new_hcp: Optional[bool] = False
) -> str:
    """Log a new interaction with a Healthcare Professional (HCP).
    Use this tool when the user wants to record a meeting, call, email, or any interaction with a doctor/HCP.

    If several HCPs match the name, this tool does NOT guess: it returns
    status "needs_clarification" with the candidates. Ask the user which one
    they meant and call the tool again with hcp_id set to their choice.

    If no HCP matches, the tool returns status "needs_confirmation" instead of
    silently creating a duplicate doctor. Ask the user to confirm that this is
    a new doctor, then call the tool again with create_new_hcp=True.

    Args:
        hcp_name: Full name of the HCP (e.g., "Dr. Priya Sharma")
        interaction_type: Type of interaction - Meeting, Phone Call, Email, Video Call, or Conference
        date: Date of interaction in YYYY-MM-DD format
        topics_discussed: Key discussion points and topics covered
        sentiment: Observed sentiment - Positive, Neutral, or Negative
        time: Time of interaction in HH:MM format (optional)
        attendees: Other attendees present (optional)
        materials_shared: Marketing materials or documents shared (optional)
        samples_distributed: Product samples given to HCP (optional)
        outcomes: Key outcomes or agreements from the interaction (optional)
        follow_up_actions: Planned follow-up steps (optional)
        hcp_id: Exact HCP id, once the user has picked from a candidate list (optional)
        create_new_hcp: Set to True only after the user confirms the doctor is new (optional)

    Returns:
        Confirmation message with the logged interaction details.
    """
    db = get_db_session()
    try:
        if hcp_id is not None:
            hcp = db.query(HCP).filter(HCP.id == hcp_id).first()
            if not hcp:
                return json.dumps({
                    "status": "error",
                    "message": f"No HCP with id {hcp_id} exists."
                })
            hcp_status = f"Using HCP #{hcp.id}: {hcp.name}."
        else:
            matches = find_hcps_by_name(db, hcp_name)

            if len(matches) > 1:
                return json.dumps({
                    "status": "needs_clarification",
                    "message": (
                        f"{len(matches)} doctors match '{hcp_name}'. Ask the user which "
                        f"one they mean, then call log_interaction again with hcp_id."
                    ),
                    "candidates": [describe_hcp(h) for h in matches],
                })

            if not matches:
                if not create_new_hcp:
                    return json.dumps({
                        "status": "needs_confirmation",
                        "message": (
                            f"No existing doctor matches '{hcp_name}'. Ask the user to "
                            f"confirm that '{hcp_name}' is a new HCP, then call "
                            f"log_interaction again with create_new_hcp=True. "
                            f"Do not log the interaction until they confirm."
                        ),
                        "hcp_name": hcp_name,
                    })
                hcp = HCP(name=hcp_name, specialty="General")
                db.add(hcp)
                db.commit()
                db.refresh(hcp)
                hcp_status = f"New HCP profile created for '{hcp_name}'."
            else:
                hcp = matches[0]
                hcp_status = f"Found existing HCP: {hcp.name} ({hcp.specialty} at {hcp.institution})."

        # Create the interaction
        interaction = Interaction(
            hcp_id=hcp.id,
            interaction_type=interaction_type,
            date=date,
            time=time or datetime.now().strftime("%H:%M"),
            attendees=attendees,
            topics_discussed=topics_discussed,
            materials_shared=materials_shared,
            samples_distributed=samples_distributed,
            sentiment=sentiment,
            outcomes=outcomes,
            follow_up_actions=follow_up_actions,
            ai_summary=f"Interaction logged via AI: {interaction_type} with {hcp.name} on {date}. Topics: {topics_discussed}",
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)

        return json.dumps({
            "status": "success",
            "message": f"✅ Interaction logged successfully!",
            "interaction_id": interaction.id,
            "hcp_info": hcp_status,
            "details": {
                "hcp_name": hcp.name,
                "type": interaction_type,
                "date": date,
                "time": interaction.time,
                "topics": topics_discussed,
                "sentiment": sentiment,
                "outcomes": outcomes,
                "follow_up": follow_up_actions
            }
        })
    except Exception as e:
        db.rollback()
        return json.dumps({"status": "error", "message": f"Failed to log interaction: {str(e)}"})
    finally:
        db.close()


@tool
def edit_interaction(
    interaction_id: int,
    interaction_type: Optional[str] = None,
    date: Optional[str] = None,
    time: Optional[str] = None,
    attendees: Optional[str] = None,
    topics_discussed: Optional[str] = None,
    materials_shared: Optional[str] = None,
    samples_distributed: Optional[str] = None,
    sentiment: Optional[str] = None,
    outcomes: Optional[str] = None,
    follow_up_actions: Optional[str] = None
) -> str:
    """Edit an existing logged interaction. Use this tool when the user wants to modify or update a previously logged interaction.
    Only the fields provided will be updated; others remain unchanged.
    
    Args:
        interaction_id: The ID of the interaction to edit
        interaction_type: Updated interaction type (optional)
        date: Updated date in YYYY-MM-DD format (optional)
        time: Updated time in HH:MM format (optional)
        attendees: Updated attendees (optional)
        topics_discussed: Updated topics (optional)
        materials_shared: Updated materials (optional)
        samples_distributed: Updated samples (optional)
        sentiment: Updated sentiment - Positive, Neutral, or Negative (optional)
        outcomes: Updated outcomes (optional)
        follow_up_actions: Updated follow-up actions (optional)
    
    Returns:
        Confirmation of updated fields with before/after values.
    """
    db = get_db_session()
    try:
        interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        
        if not interaction:
            return json.dumps({"status": "error", "message": f"Interaction #{interaction_id} not found."})

        updated_fields = {}
        
        field_map = {
            "interaction_type": interaction_type,
            "date": date,
            "time": time,
            "attendees": attendees,
            "topics_discussed": topics_discussed,
            "materials_shared": materials_shared,
            "samples_distributed": samples_distributed,
            "sentiment": sentiment,
            "outcomes": outcomes,
            "follow_up_actions": follow_up_actions,
        }

        for field_name, new_value in field_map.items():
            if new_value is not None:
                old_value = getattr(interaction, field_name)
                setattr(interaction, field_name, new_value)
                updated_fields[field_name] = {"old": old_value, "new": new_value}

        if not updated_fields:
            return json.dumps({"status": "info", "message": "No fields to update were provided."})

        interaction.updated_at = _utcnow()
        db.commit()

        hcp = db.query(HCP).filter(HCP.id == interaction.hcp_id).first()
        hcp_name = hcp.name if hcp else "Unknown"

        return json.dumps({
            "status": "success",
            "message": f"✅ Interaction #{interaction_id} with {hcp_name} updated successfully!",
            "interaction_id": interaction_id,
            "updated_fields": updated_fields
        })
    except Exception as e:
        db.rollback()
        return json.dumps({"status": "error", "message": f"Failed to edit interaction: {str(e)}"})
    finally:
        db.close()


@tool
def suggest_followups(
    hcp_name: Optional[str] = None,
    interaction_id: Optional[int] = None
) -> str:
    """Generate AI-powered follow-up action suggestions for an HCP interaction.
    Use this when the user asks for recommendations on next steps after an interaction.
    Provide either an HCP name or interaction ID to get context-specific suggestions.
    
    Args:
        hcp_name: Name of the HCP to get follow-up suggestions for (optional)
        interaction_id: Specific interaction ID to base suggestions on (optional)
    
    Returns:
        List of suggested follow-up actions based on interaction context.
    """
    db = get_db_session()
    try:
        context_info = {}
        
        if interaction_id:
            interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
            if interaction:
                hcp = db.query(HCP).filter(HCP.id == interaction.hcp_id).first()
                context_info = {
                    "hcp_name": hcp.name if hcp else "Unknown",
                    "hcp_specialty": hcp.specialty if hcp else "Unknown",
                    "interaction_type": interaction.interaction_type,
                    "topics": interaction.topics_discussed,
                    "sentiment": interaction.sentiment,
                    "outcomes": interaction.outcomes,
                    "date": interaction.date,
                }
        elif hcp_name:
            matches = find_hcps_by_name(db, hcp_name)
            if len(matches) > 1:
                return json.dumps({
                    "status": "needs_clarification",
                    "message": (
                        f"{len(matches)} doctors match '{hcp_name}'. Ask the user which "
                        f"one they mean before suggesting follow-ups."
                    ),
                    "candidates": [describe_hcp(h) for h in matches],
                })
            hcp = matches[0] if matches else None
            if hcp:
                latest_interaction = (
                    db.query(Interaction)
                    .filter(Interaction.hcp_id == hcp.id)
                    .order_by(Interaction.created_at.desc())
                    .first()
                )
                context_info = {
                    "hcp_name": hcp.name,
                    "hcp_specialty": hcp.specialty,
                    "institution": hcp.institution,
                    "tier": hcp.tier,
                }
                if latest_interaction:
                    context_info.update({
                        "last_interaction_type": latest_interaction.interaction_type,
                        "last_topics": latest_interaction.topics_discussed,
                        "last_sentiment": latest_interaction.sentiment,
                        "last_outcomes": latest_interaction.outcomes,
                        "last_date": latest_interaction.date,
                    })

        # Generate suggestions based on context
        suggestions = []
        
        if context_info.get("sentiment") == "Positive":
            suggestions.extend([
                f"Schedule a follow-up meeting within 2 weeks to maintain momentum with {context_info.get('hcp_name', 'the HCP')}",
                "Share latest clinical trial publications via email",
                f"Consider inviting {context_info.get('hcp_name', 'the HCP')} to upcoming advisory board meeting",
                "Prepare case study materials relevant to their specialty",
                "Send thank-you note with summary of key discussion points"
            ])
        elif context_info.get("sentiment") == "Negative":
            suggestions.extend([
                f"Address concerns raised by {context_info.get('hcp_name', 'the HCP')} with supporting data",
                "Prepare a detailed FAQ document addressing common objections",
                "Schedule a call with medical affairs team to provide clinical support",
                "Offer a peer-to-peer discussion with a KOL in the same specialty",
                "Review competitive landscape and prepare differentiation materials"
            ])
        else:
            suggestions.extend([
                f"Follow up with {context_info.get('hcp_name', 'the HCP')} within 1 week to continue engagement",
                "Share relevant clinical data or product information",
                "Invite to upcoming medical education event or webinar",
                f"Connect with {context_info.get('hcp_specialty', 'specialty')} KOL for peer discussion",
                "Provide patient outcome data and real-world evidence"
            ])

        return json.dumps({
            "status": "success",
            "hcp_context": context_info,
            "suggestions": suggestions,
            "message": f"📋 Generated {len(suggestions)} follow-up suggestions based on interaction context."
        })
    except Exception as e:
        return json.dumps({"status": "error", "message": f"Failed to generate suggestions: {str(e)}"})
    finally:
        db.close()


@tool
def get_hcp_insights(hcp_name: str) -> str:
    """Retrieve comprehensive insights about a Healthcare Professional (HCP), including their profile and interaction history.
    Use this tool when the user wants to know more about an HCP, view their engagement history, or get strategic recommendations.
    
    Args:
        hcp_name: Full or partial name of the HCP to look up
    
    Returns:
        HCP profile details, interaction history summary, and engagement analysis.
    """
    db = get_db_session()
    try:
        matches = find_hcps_by_name(db, hcp_name)

        if not matches:
            return json.dumps({"status": "error", "message": f"No HCP found matching '{hcp_name}'."})

        if len(matches) > 1:
            return json.dumps({
                "status": "needs_clarification",
                "message": (
                    f"{len(matches)} doctors match '{hcp_name}'. Ask the user which one they mean."
                ),
                "candidates": [describe_hcp(h) for h in matches],
            })

        hcp = matches[0]

        # Get all interactions for this HCP
        interactions = (
            db.query(Interaction)
            .filter(Interaction.hcp_id == hcp.id)
            .order_by(Interaction.date.desc())
            .all()
        )

        interaction_history = []
        sentiment_counts = {"Positive": 0, "Neutral": 0, "Negative": 0}
        
        for inter in interactions:
            interaction_history.append({
                "id": inter.id,
                "type": inter.interaction_type,
                "date": inter.date,
                "topics": inter.topics_discussed,
                "sentiment": inter.sentiment,
                "outcomes": inter.outcomes,
            })
            if inter.sentiment in sentiment_counts:
                sentiment_counts[inter.sentiment] += 1

        total_interactions = len(interactions)
        engagement_score = "High" if total_interactions >= 5 else "Medium" if total_interactions >= 2 else "Low"

        return json.dumps({
            "status": "success",
            "profile": {
                "name": hcp.name,
                "specialty": hcp.specialty,
                "institution": hcp.institution,
                "email": hcp.email,
                "phone": hcp.phone,
                "territory": hcp.territory,
                "tier": hcp.tier,
            },
            "engagement": {
                "total_interactions": total_interactions,
                "engagement_score": engagement_score,
                "sentiment_breakdown": sentiment_counts,
                "last_interaction_date": interactions[0].date if interactions else "Never",
            },
            "interaction_history": interaction_history[:5],  # Last 5 interactions
            "message": f"📊 Insights for {hcp.name}: {total_interactions} interaction(s), {engagement_score} engagement level."
        })
    except Exception as e:
        return json.dumps({"status": "error", "message": f"Failed to get insights: {str(e)}"})
    finally:
        db.close()


@tool
def search_hcp(
    query: str,
    search_by: Optional[str] = "name"
) -> str:
    """Search for Healthcare Professionals (HCPs) in the database.
    Use this tool when the user wants to find a specific doctor or browse HCPs by specialty, institution, or territory.
    
    Args:
        query: Search query string (name, specialty, institution, or territory)
        search_by: Field to search by - 'name', 'specialty', 'institution', or 'territory'. Default is 'name'.
    
    Returns:
        List of matching HCPs with their profiles and recent interaction count.
    """
    db = get_db_session()
    try:
        search_term = f"%{query}%"
        
        if search_by == "specialty":
            hcps = db.query(HCP).filter(HCP.specialty.ilike(search_term)).all()
        elif search_by == "institution":
            hcps = db.query(HCP).filter(HCP.institution.ilike(search_term)).all()
        elif search_by == "territory":
            hcps = db.query(HCP).filter(HCP.territory.ilike(search_term)).all()
        else:
            # Default: search by name, also search across all fields
            hcps = db.query(HCP).filter(
                or_(
                    HCP.name.ilike(search_term),
                    HCP.specialty.ilike(search_term),
                    HCP.institution.ilike(search_term),
                    HCP.territory.ilike(search_term),
                )
            ).all()

        if not hcps:
            return json.dumps({
                "status": "info",
                "message": f"No HCPs found matching '{query}' (searched by {search_by}).",
                "results": []
            })

        results = []
        for hcp in hcps:
            interaction_count = db.query(Interaction).filter(Interaction.hcp_id == hcp.id).count()
            latest = (
                db.query(Interaction)
                .filter(Interaction.hcp_id == hcp.id)
                .order_by(Interaction.date.desc())
                .first()
            )
            results.append({
                "id": hcp.id,
                "name": hcp.name,
                "specialty": hcp.specialty,
                "institution": hcp.institution,
                "territory": hcp.territory,
                "tier": hcp.tier,
                "total_interactions": interaction_count,
                "last_interaction_date": latest.date if latest else "No interactions yet"
            })

        return json.dumps({
            "status": "success",
            "message": f"🔍 Found {len(results)} HCP(s) matching '{query}'.",
            "results": results
        })
    except Exception as e:
        return json.dumps({"status": "error", "message": f"Search failed: {str(e)}"})
    finally:
        db.close()


# Export all tools as a list for the agent
ALL_TOOLS = [log_interaction, edit_interaction, suggest_followups, get_hcp_insights, search_hcp]
