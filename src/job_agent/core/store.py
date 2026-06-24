"""SQLite persistence: track every job seen, its score, and its status."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from .models import Job, now_iso

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id          TEXT PRIMARY KEY,
    title       TEXT,
    company     TEXT,
    location    TEXT,
    remote      INTEGER,
    url         TEXT,
    description TEXT,
    salary_min  REAL,
    salary_max  REAL,
    currency    TEXT,
    posted_at   TEXT,
    source      TEXT,
    score       INTEGER,
    reasons     TEXT,
    concerns    TEXT,
    status      TEXT DEFAULT 'new',   -- new | seen | applied | dismissed
    digested    INTEGER DEFAULT 0,    -- 1 once included in a digest
    first_seen  TEXT,
    last_seen   TEXT
);
"""


class Store:
    def __init__(self, path: Path | str):
        self.conn = sqlite3.connect(str(path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def upsert(self, job: Job) -> bool:
        """Insert a job; return True if it's new to the DB."""
        ts = now_iso()
        existing = self.conn.execute(
            "SELECT id FROM jobs WHERE id = ?", (job.id,)
        ).fetchone()
        if existing:
            self.conn.execute(
                "UPDATE jobs SET last_seen = ? WHERE id = ?", (ts, job.id)
            )
            self.conn.commit()
            return False

        self.conn.execute(
            """INSERT INTO jobs (id, title, company, location, remote, url,
                   description, salary_min, salary_max, currency, posted_at,
                   source, status, first_seen, last_seen)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?, 'new', ?, ?)""",
            (
                job.id, job.title, job.company, job.location,
                None if job.remote is None else int(job.remote),
                job.url, job.description, job.salary_min, job.salary_max,
                job.currency, job.posted_at, job.source, ts, ts,
            ),
        )
        self.conn.commit()
        return True

    def unranked(self, limit: int) -> list[Job]:
        """New jobs that haven't been scored yet."""
        rows = self.conn.execute(
            "SELECT * FROM jobs WHERE score IS NULL AND status = 'new' "
            "ORDER BY first_seen DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [self._row_to_job(r) for r in rows]

    def save_score(self, job_id: str, score: int, reasons: str, concerns: str) -> None:
        self.conn.execute(
            "UPDATE jobs SET score = ?, reasons = ?, concerns = ? WHERE id = ?",
            (score, reasons, concerns, job_id),
        )
        self.conn.commit()

    def digest_candidates(self, min_score: int, limit: int) -> list[Job]:
        """Scored, not-yet-digested jobs above the score threshold."""
        rows = self.conn.execute(
            "SELECT * FROM jobs WHERE digested = 0 AND score >= ? "
            "AND status = 'new' ORDER BY score DESC LIMIT ?",
            (min_score, limit),
        ).fetchall()
        return [self._row_to_job(r) for r in rows]

    def mark_digested(self, job_ids: list[str]) -> None:
        self.conn.executemany(
            "UPDATE jobs SET digested = 1, status = 'seen' WHERE id = ?",
            [(j,) for j in job_ids],
        )
        self.conn.commit()

    @staticmethod
    def _row_to_job(r: sqlite3.Row) -> Job:
        return Job(
            id=r["id"], title=r["title"], company=r["company"],
            location=r["location"],
            remote=None if r["remote"] is None else bool(r["remote"]),
            url=r["url"], description=r["description"] or "",
            salary_min=r["salary_min"], salary_max=r["salary_max"],
            currency=r["currency"], posted_at=r["posted_at"], source=r["source"],
            score=r["score"], reasons=r["reasons"], concerns=r["concerns"],
        )
