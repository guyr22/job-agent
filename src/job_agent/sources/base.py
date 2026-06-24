"""Source connector interface and shared HTTP helpers."""

from __future__ import annotations

import logging
from typing import Iterable

import httpx

from ..config import Env, Profile
from ..core.models import Job

log = logging.getLogger(__name__)

USER_AGENT = "job-agent/0.1 (+https://github.com/guyr22/job-agent)"
TIMEOUT = httpx.Timeout(20.0)


class Source:
    """Base class. Subclasses implement `fetch` and set `name`."""

    name: str = "base"

    def enabled(self, env: Env) -> bool:  # noqa: ARG002
        """Whether required credentials are present. Default: always on."""
        return True

    def fetch(self, profile: Profile, env: Env) -> list[Job]:
        raise NotImplementedError

    # -- helpers -------------------------------------------------------------
    @staticmethod
    def _get(url: str, *, params=None, headers=None) -> httpx.Response:
        h = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if headers:
            h.update(headers)
        resp = httpx.get(url, params=params, headers=h, timeout=TIMEOUT)
        resp.raise_for_status()
        return resp


def collect(sources: Iterable[Source], profile: Profile, env: Env) -> list[Job]:
    """Run every enabled source, tolerating individual failures."""
    jobs: list[Job] = []
    for src in sources:
        if not src.enabled(env):
            log.info("skip %s (missing credentials)", src.name)
            continue
        try:
            found = src.fetch(profile, env)
            log.info("%s: %d jobs", src.name, len(found))
            jobs.extend(found)
        except Exception as exc:  # one bad source shouldn't sink the run
            log.warning("%s failed: %s", src.name, exc)
    return [j.finalize() for j in jobs]
