"""Orchestrate one full run: fetch -> dedup/store -> rank -> email digest."""

from __future__ import annotations

import argparse
import logging
import sys

from .config import DEFAULT_DB, load_env, load_profile
from .core import digest
from .core.ranker import Ranker, prefilter
from .core.store import Store
from .sources.adzuna import Adzuna
from .sources.ats import ATS
from .sources.base import collect
from .sources.jsearch import JSearch
from .sources.remotive import Remotive

log = logging.getLogger("job_agent")

SOURCES = [Adzuna(), Remotive(), JSearch(), ATS()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the job-search agent.")
    parser.add_argument("--no-email", action="store_true", help="print digest instead of emailing")
    parser.add_argument("--db", default=str(DEFAULT_DB))
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )

    profile = load_profile()
    env = load_env()
    if not env.gemini_api_key:
        log.error("GEMINI_API_KEY is not set; cannot rank. Copy .env.example to .env.")
        return 1

    store = Store(args.db)

    # 1. Fetch from every enabled source.
    jobs = collect(SOURCES, profile, env)
    log.info("fetched %d jobs total", len(jobs))

    # 2. Dedup + store; keep only ones new to the DB.
    new_jobs = [j for j in jobs if store.upsert(j)]
    log.info("%d new jobs (after dedup)", len(new_jobs))

    # 3. Pre-filter, then rank the survivors with Gemini.
    candidates = prefilter(store.unranked(profile.max_jobs_to_rank), profile)
    log.info("%d jobs pass pre-filter; ranking with %s", len(candidates), profile.ranker_model)
    ranker = Ranker(env.gemini_api_key, profile.ranker_model)
    for job in candidates:
        try:
            s = ranker.score(job, profile)
            store.save_score(job.id, s.score, s.reasons, s.concerns)
        except Exception as exc:
            log.warning("ranking failed for %s: %s", job.title, exc)

    # 4. Build digest of top new jobs above the threshold.
    picks = store.digest_candidates(profile.min_score_for_digest, profile.max_jobs_in_digest)
    log.info("%d jobs make the digest", len(picks))

    if args.no_email:
        print(digest.render(picks))
    else:
        digest.send(picks, env)
    store.mark_digested([j.id for j in picks])

    store.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
