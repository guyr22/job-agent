"""JSearch (RapidAPI): aggregates Google-for-Jobs results, including
LinkedIn / Indeed / Glassdoor postings — a compliant way to get LinkedIn
coverage without scraping. Free tier key from RapidAPI."""

from __future__ import annotations

from ..config import Env, Profile
from ..core.models import Job
from .base import Source

URL = "https://jsearch.p.rapidapi.com/search"
HOST = "jsearch.p.rapidapi.com"


class JSearch(Source):
    name = "jsearch"

    def enabled(self, env: Env) -> bool:
        return bool(env.rapidapi_key)

    def fetch(self, profile: Profile, env: Env) -> list[Job]:
        title = profile.titles[0] if profile.titles else "software engineer"
        loc = profile.locations[0] if profile.locations else "remote"
        query = f"{title} in {loc}"
        params = {
            "query": query,
            "page": "1",
            "num_pages": "1",
        }
        if profile.remote == "remote":
            params["work_from_home"] = "true"
        headers = {
            "X-RapidAPI-Key": env.rapidapi_key,
            "X-RapidAPI-Host": HOST,
        }
        data = self._get(URL, params=params, headers=headers).json()
        jobs: list[Job] = []
        for r in data.get("data", []):
            city = r.get("job_city") or ""
            country = r.get("job_country") or ""
            location = ", ".join(p for p in (city, country) if p) or "Remote"
            jobs.append(
                Job(
                    title=r.get("job_title", ""),
                    company=r.get("employer_name", ""),
                    location=location,
                    remote=r.get("job_is_remote"),
                    url=r.get("job_apply_link", ""),
                    description=r.get("job_description", ""),
                    salary_min=r.get("job_min_salary"),
                    salary_max=r.get("job_max_salary"),
                    currency=r.get("job_salary_currency"),
                    posted_at=r.get("job_posted_at_datetime_utc"),
                    source=f"{self.name}:{r.get('job_publisher', '')}",
                )
            )
        return jobs
