"""Core data models shared across the agent."""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field


def _slug(text: str) -> str:
    """Normalize a string for stable, source-independent IDs."""
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def make_job_id(title: str, company: str, location: str) -> str:
    """Stable id so the same posting from different sources dedups to one row."""
    raw = f"{_slug(company)}|{_slug(title)}|{_slug(location)}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


class Job(BaseModel):
    """A normalized job posting from any source."""

    id: str = ""
    title: str
    company: str = ""
    location: str = ""
    remote: Optional[bool] = None
    url: str = ""
    description: str = ""
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    currency: Optional[str] = None
    posted_at: Optional[str] = None  # ISO date string
    source: str = ""

    # Filled in by the ranker.
    score: Optional[int] = None
    reasons: Optional[str] = None
    concerns: Optional[str] = None

    def finalize(self) -> "Job":
        """Compute the id if missing. Call after building from a source."""
        if not self.id:
            self.id = make_job_id(self.title, self.company, self.location)
        return self


class Score(BaseModel):
    """Structured ranking result returned by the LLM."""

    score: int = Field(ge=0, le=100, description="Relevance to the candidate, 0-100")
    reasons: str = Field(description="Why this job fits the candidate (1-2 sentences)")
    concerns: str = Field(description="Caveats or mismatches, if any (1 sentence)")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
