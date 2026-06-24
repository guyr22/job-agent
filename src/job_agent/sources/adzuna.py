"""Adzuna job board API. Free key from https://developer.adzuna.com/"""

from __future__ import annotations

from ..config import Env, Profile
from ..core.models import Job
from .base import Source

BASE = "https://api.adzuna.com/v1/api/jobs"


class Adzuna(Source):
    name = "adzuna"

    def enabled(self, env: Env) -> bool:
        return bool(env.adzuna_app_id and env.adzuna_app_key)

    def fetch(self, profile: Profile, env: Env) -> list[Job]:
        jobs: list[Job] = []
        what = " ".join(profile.titles[:3] + profile.keywords[:2]).strip()
        where = profile.locations[0] if profile.locations else ""
        params = {
            "app_id": env.adzuna_app_id,
            "app_key": env.adzuna_app_key,
            "what": what or "software engineer",
            "results_per_page": 50,
            "content-type": "application/json",
        }
        if where and where.lower() != "remote":
            params["where"] = where
        if profile.min_salary:
            params["salary_min"] = int(profile.min_salary)

        url = f"{BASE}/{profile.country}/search/1"
        data = self._get(url, params=params).json()
        for r in data.get("results", []):
            jobs.append(
                Job(
                    title=r.get("title", ""),
                    company=(r.get("company") or {}).get("display_name", ""),
                    location=(r.get("location") or {}).get("display_name", ""),
                    url=r.get("redirect_url", ""),
                    description=r.get("description", ""),
                    salary_min=r.get("salary_min"),
                    salary_max=r.get("salary_max"),
                    currency=profile.currency,
                    posted_at=r.get("created"),
                    source=self.name,
                )
            )
        return jobs
