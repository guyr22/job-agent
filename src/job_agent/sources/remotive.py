"""Remotive: free public API of remote jobs. No key required."""

from __future__ import annotations

import re

from ..config import Env, Profile
from ..core.models import Job
from .base import Source

URL = "https://remotive.com/api/remote-jobs"
_TAGS = re.compile(r"<[^>]+>")


class Remotive(Source):
    name = "remotive"

    def fetch(self, profile: Profile, env: Env) -> list[Job]:  # noqa: ARG002
        search = (profile.titles[0] if profile.titles else "software").strip()
        data = self._get(URL, params={"search": search, "limit": 50}).json()
        jobs: list[Job] = []
        for r in data.get("jobs", []):
            desc = _TAGS.sub(" ", r.get("description", ""))
            jobs.append(
                Job(
                    title=r.get("title", ""),
                    company=r.get("company_name", ""),
                    location=r.get("candidate_required_location", "Remote"),
                    remote=True,
                    url=r.get("url", ""),
                    description=desc,
                    posted_at=r.get("publication_date"),
                    source=self.name,
                )
            )
        return jobs
