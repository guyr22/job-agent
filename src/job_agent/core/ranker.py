"""Two-stage ranking: cheap rule-based pre-filter, then Gemini LLM scoring."""

from __future__ import annotations

import logging

from google import genai
from google.genai import types

from ..config import Profile
from .models import Job, Score

log = logging.getLogger(__name__)

SYSTEM = (
    "You are a job-matching assistant. Given a candidate profile and a single job "
    "posting, judge how well the job fits the candidate. Be skeptical and concrete. "
    "Score 0-100: 80+ excellent fit, 60-79 good, 40-59 marginal, <40 poor."
)


def prefilter(jobs: list[Job], profile: Profile) -> list[Job]:
    """Drop obviously-irrelevant jobs before spending LLM calls."""
    exclude = [e.lower() for e in profile.exclude]
    must = [m.lower() for m in profile.must_have]
    kept: list[Job] = []
    for job in jobs:
        hay = f"{job.title} {job.description}".lower()
        if any(term in hay for term in exclude):
            continue
        if must and not any(term in hay for term in must):
            continue
        if profile.min_salary and job.salary_max and job.salary_max < profile.min_salary:
            continue
        kept.append(job)
    return kept


def _prompt(job: Job, profile: Profile) -> str:
    return (
        f"CANDIDATE PROFILE:\n{profile.resume_summary}\n"
        f"Desired titles: {', '.join(profile.titles)}\n"
        f"Nice to have: {', '.join(profile.nice_to_have)}\n"
        f"Seniority: {profile.seniority} | Remote pref: {profile.remote} | "
        f"Locations: {', '.join(profile.locations)}\n\n"
        f"JOB POSTING:\n"
        f"Title: {job.title}\nCompany: {job.company}\nLocation: {job.location}\n"
        f"Salary: {job.salary_min}-{job.salary_max} {job.currency or ''}\n"
        f"Description: {job.description[:4000]}\n"
    )


class Ranker:
    def __init__(self, api_key: str, model: str):
        self.client = genai.Client(api_key=api_key)
        self.model = model

    def score(self, job: Job, profile: Profile) -> Score:
        resp = self.client.models.generate_content(
            model=self.model,
            contents=_prompt(job, profile),
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM,
                response_mime_type="application/json",
                response_schema=Score,
                temperature=0.2,
            ),
        )
        parsed = resp.parsed
        if isinstance(parsed, Score):
            return parsed
        # Fallback if the SDK didn't auto-parse.
        return Score.model_validate_json(resp.text)
