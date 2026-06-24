"""Smoke tests for dedup, store, and the pre-filter — no network/LLM needed."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from job_agent.config import Profile  # noqa: E402
from job_agent.core.models import Job, make_job_id  # noqa: E402
from job_agent.core.ranker import prefilter  # noqa: E402
from job_agent.core.store import Store  # noqa: E402


def test_stable_id_dedup():
    a = make_job_id("Backend Engineer", "Acme", "Remote")
    b = make_job_id("backend engineer ", " acme", "REMOTE")
    assert a == b


def test_store_marks_new_once(tmp_path):
    store = Store(tmp_path / "t.db")
    job = Job(title="Dev", company="Acme", location="Remote").finalize()
    assert store.upsert(job) is True   # first time -> new
    assert store.upsert(job) is False  # second time -> already seen
    store.close()


def test_prefilter_excludes_and_requires():
    profile = Profile(exclude=["clearance"], must_have=["python"])
    jobs = [
        Job(title="Python Dev", description="build APIs in python").finalize(),
        Job(title="Python Dev", description="requires security clearance python").finalize(),
        Job(title="Java Dev", description="spring boot").finalize(),
    ]
    kept = prefilter(jobs, profile)
    assert len(kept) == 1
    assert kept[0].description.startswith("build APIs")
