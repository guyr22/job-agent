"""Load and validate the user profile (YAML) and environment (.env)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROFILE = PROJECT_ROOT / "config" / "profile.yaml"
DEFAULT_DB = PROJECT_ROOT / "jobs.db"


class Watchlist(BaseModel):
    greenhouse: list[str] = Field(default_factory=list)
    lever: list[str] = Field(default_factory=list)
    ashby: list[str] = Field(default_factory=list)


class Profile(BaseModel):
    titles: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    must_have: list[str] = Field(default_factory=list)
    nice_to_have: list[str] = Field(default_factory=list)
    exclude: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    remote: str = "any"
    relocation: bool = False
    seniority: str = "any"
    min_salary: float = 0
    currency: str = "USD"
    country: str = "us"
    companies_watchlist: Watchlist = Field(default_factory=Watchlist)
    resume_summary: str = ""
    ranker_model: str = "gemini-2.5-flash"
    min_score_for_digest: int = 60
    max_jobs_in_digest: int = 25
    max_jobs_to_rank: int = 80


class Env(BaseModel):
    gemini_api_key: Optional[str] = None
    adzuna_app_id: Optional[str] = None
    adzuna_app_key: Optional[str] = None
    rapidapi_key: Optional[str] = None
    smtp_host: Optional[str] = None
    smtp_port: int = 587
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    digest_from: Optional[str] = None
    digest_to: Optional[str] = None


def load_profile(path: Path | str = DEFAULT_PROFILE) -> Profile:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    return Profile(**data)


def load_env() -> Env:
    load_dotenv(PROJECT_ROOT / ".env")
    return Env(
        gemini_api_key=os.getenv("GEMINI_API_KEY"),
        adzuna_app_id=os.getenv("ADZUNA_APP_ID"),
        adzuna_app_key=os.getenv("ADZUNA_APP_KEY"),
        rapidapi_key=os.getenv("RAPIDAPI_KEY"),
        smtp_host=os.getenv("SMTP_HOST"),
        smtp_port=int(os.getenv("SMTP_PORT", "587")),
        smtp_user=os.getenv("SMTP_USER"),
        smtp_password=os.getenv("SMTP_PASSWORD"),
        digest_from=os.getenv("DIGEST_FROM"),
        digest_to=os.getenv("DIGEST_TO"),
    )
