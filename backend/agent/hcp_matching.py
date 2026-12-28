"""
HCP name matching.

A plain substring search is not good enough for doctor names: searching for
"Dr. Sharma" with ``LIKE '%Dr. Sharma%'`` does not find "Dr. Priya Sharma",
so the agent used to create a duplicate HCP record instead of reusing the
existing one.

This module matches names in decreasing order of confidence and stops at the
first tier that produces any hit:

1. exact match, ignoring case
2. exact match after normalisation (titles, punctuation and spacing removed)
3. token subset - every word of the query appears in the stored name
   ("sharma" and "dr sharma" both match "Dr. Priya Sharma")
4. substring, as a last resort

Returning *all* matches of the winning tier is deliberate: the caller must ask
the user which doctor they meant when more than one comes back.
"""

import re
from typing import List

from sqlalchemy.orm import Session

from models import HCP

# Honorifics and qualifications that carry no identifying information.
_TITLES = {
    "dr",
    "dr.",
    "doctor",
    "prof",
    "prof.",
    "professor",
    "mr",
    "mr.",
    "mrs",
    "mrs.",
    "ms",
    "ms.",
    "miss",
    "md",
    "mbbs",
    "phd",
}

_PUNCTUATION = re.compile(r"[^\w\s]", flags=re.UNICODE)
_WHITESPACE = re.compile(r"\s+")


def normalize_name(name: str) -> str:
    """Lowercase a name and drop titles, punctuation and extra spacing.

    >>> normalize_name("Dr. Priya  Sharma")
    'priya sharma'
    """
    if not name:
        return ""
    lowered = _PUNCTUATION.sub(" ", name.lower())
    words = [w for w in _WHITESPACE.split(lowered) if w and w not in _TITLES]
    return " ".join(words)


def name_tokens(name: str) -> List[str]:
    """The meaningful words of a name, normalised."""
    normalized = normalize_name(name)
    return normalized.split() if normalized else []


def find_hcps_by_name(db: Session, name: str) -> List[HCP]:
    """Find every HCP whose name matches ``name`` at the best available tier.

    Returns an empty list when nothing matches, one entry when the match is
    unambiguous, and several when the caller needs to ask the user to choose.
    """
    query = (name or "").strip()
    if not query:
        return []

    all_hcps = db.query(HCP).order_by(HCP.name).all()
    if not all_hcps:
        return []

    # Tier 1 - exact, ignoring case.
    lowered = query.lower()
    exact = [h for h in all_hcps if (h.name or "").lower() == lowered]
    if exact:
        return exact

    # Tier 2 - exact once titles and punctuation are stripped.
    normalized_query = normalize_name(query)
    if normalized_query:
        normalized_exact = [
            h for h in all_hcps if normalize_name(h.name) == normalized_query
        ]
        if normalized_exact:
            return normalized_exact

    # Tier 3 - every word of the query appears in the stored name.
    query_tokens = name_tokens(query)
    if query_tokens:
        token_matches = [
            h
            for h in all_hcps
            if set(query_tokens).issubset(set(name_tokens(h.name)))
        ]
        if token_matches:
            return token_matches

    # Tier 4 - substring, for partial words such as "Shar".
    if normalized_query:
        substring = [
            h for h in all_hcps if normalized_query in normalize_name(h.name)
        ]
        if substring:
            return substring

    return []


def describe_hcp(hcp: HCP) -> dict:
    """A compact HCP description, for disambiguation prompts and tool output."""
    return {
        "id": hcp.id,
        "name": hcp.name,
        "specialty": hcp.specialty,
        "institution": hcp.institution,
        "territory": hcp.territory,
    }
