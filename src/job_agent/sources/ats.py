"""Company ATS connectors: poll public job-board JSON endpoints for the
companies on your watchlist (Greenhouse, Lever, Ashby)."""

from __future__ import annotations

import re

from ..config import Env, Profile
from ..core.models import Job
from .base import Source

_TAGS = re.compile(r"<[^>]+>")


def _clean(html: str) -> str:
    return _TAGS.sub(" ", html or "")


class ATS(Source):
    name = "ats"

    def fetch(self, profile: Profile, env: Env) -> list[Job]:  # noqa: ARG002
        wl = profile.companies_watchlist
        jobs: list[Job] = []
        for slug in wl.greenhouse:
            jobs.extend(self._greenhouse(slug))
        for slug in wl.lever:
            jobs.extend(self._lever(slug))
        for slug in wl.ashby:
            jobs.extend(self._ashby(slug))
        return jobs

    def _greenhouse(self, slug: str) -> list[Job]:
        url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
        data = self._get(url).json()
        out = []
        for r in data.get("jobs", []):
            out.append(
                Job(
                    title=r.get("title", ""),
                    company=slug,
                    location=(r.get("location") or {}).get("name", ""),
                    url=r.get("absolute_url", ""),
                    description=_clean(r.get("content", "")),
                    posted_at=r.get("updated_at"),
                    source=f"greenhouse:{slug}",
                )
            )
        return out

    def _lever(self, slug: str) -> list[Job]:
        url = f"https://api.lever.co/v0/postings/{slug}?mode=json"
        data = self._get(url).json()
        out = []
        for r in data:
            cats = r.get("categories") or {}
            out.append(
                Job(
                    title=r.get("text", ""),
                    company=slug,
                    location=cats.get("location", ""),
                    url=r.get("hostedUrl", ""),
                    description=_clean(r.get("descriptionPlain") or r.get("description", "")),
                    source=f"lever:{slug}",
                )
            )
        return out

    def _ashby(self, slug: str) -> list[Job]:
        url = f"https://api.ashbyhq.com/posting-api/job-board/{slug}"
        data = self._get(url).json()
        out = []
        for r in data.get("jobs", []):
            out.append(
                Job(
                    title=r.get("title", ""),
                    company=slug,
                    location=r.get("location", ""),
                    remote=r.get("isRemote"),
                    url=r.get("jobUrl", ""),
                    description=_clean(r.get("descriptionPlain", "")),
                    source=f"ashby:{slug}",
                )
            )
        return out
