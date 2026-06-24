# Job-Search Agent — Plan

A Python agent that searches multiple sources for jobs, ranks them by relevance to
your profile using an LLM, and emails you a digest of the best new matches on a
schedule. **Scope: find & rank only** — you review and apply manually.

---

## 1. High-level architecture

```
┌─────────────┐   ┌──────────────────┐   ┌───────────────┐   ┌──────────────┐   ┌───────────┐
│  Profile +  │──▶│  Source          │──▶│  Normalize +  │──▶│  Rank        │──▶│  Email     │
│  config     │   │  connectors      │   │  dedup + store│   │  (LLM score) │   │  digest    │
│  (YAML)     │   │  (APIs/ATS/LI)   │   │  (SQLite)     │   │  (Claude)    │   │  (SMTP)    │
└─────────────┘   └──────────────────┘   └───────────────┘   └──────────────┘   └───────────┘
                                              ▲
                                    scheduler (GitHub Actions / Task Scheduler)
```

A single run = fetch → normalize → dedup against DB → rank new jobs → store → email digest of new high-scoring jobs.

---

## 2. Components

### a. Profile & config (`config/profile.yaml`)
Drives every search and the ranking. Example fields:
- `titles`: ["Backend Engineer", "Python Developer", ...]
- `keywords` / `must_have` / `nice_to_have` / `exclude`
- `locations`, `remote`: remote|hybrid|onsite, `relocation`: bool
- `seniority`, `min_salary`, `currency`
- `companies_watchlist`: Greenhouse/Lever/Ashby slugs to poll directly
- `resume_summary`: a paragraph describing you, fed to the LLM ranker

### b. Source connectors (`sources/`)
Each connector returns a list of raw postings. Plug-in interface so sources are easy to add.

| Source | How | Notes |
|---|---|---|
| **Adzuna** | Free REST API (app_id + key) | Broad aggregator, salary data |
| **Remotive** | Free public API | Remote-only roles |
| **Arbeitnow** | Free public API | EU + remote |
| **USAJobs / The Muse** | Free APIs | Optional, niche |
| **JSearch (RapidAPI)** | Aggregates Google-for-Jobs incl. **LinkedIn/Indeed/Glassdoor** postings | **Compliant way to get LinkedIn results** without scraping |
| **Company ATS** | Public JSON endpoints: Greenhouse `boards-api.greenhouse.io/v1/boards/{slug}/jobs`, Lever `api.lever.co/v0/postings/{slug}`, Ashby | Target companies on your watchlist |

> **LinkedIn note:** Direct LinkedIn scraping violates their ToS and gets blocked
> fast. The plan uses **JSearch** (which surfaces LinkedIn-sourced postings legally
> via Google for Jobs) instead. If you later want raw LinkedIn scraping, it's an
> isolated connector you can add at your own risk — the rest of the system is unaffected.

### c. Normalize + dedup (`core/models.py`, `core/store.py`)
- A `Job` dataclass: `id, title, company, location, remote, url, description, salary, posted_at, source`.
- Stable `id` = hash(company + title + location) to dedup across sources.
- **SQLite** store tracks every job seen + its score + status (`new|seen|applied|dismissed`), so each digest only contains genuinely new jobs.

### d. Ranking (`core/ranker.py`)
Two-stage to control cost:
1. **Cheap pre-filter** — drop postings failing hard rules (excluded keywords, wrong location, below min salary).
2. **LLM scoring** — send each surviving job + your `resume_summary` to the **Gemini API** (`gemini-2.5-flash` for cost/speed, or `gemini-2.5-pro` for quality). Use **structured output** (`response_schema`) so it returns clean JSON: `score 0–100`, `reasons`, and `concerns`. Optionally a Gemini embeddings (`gemini-embedding-001`) pre-rank to cut LLM calls further.

### e. Email digest (`core/digest.py`)
- Render an HTML email: top N new jobs sorted by score, each with title, company, location, salary, score, one-line "why it fits", and apply link.
- Send via SMTP (Gmail app password) or SendGrid/Resend API.

### f. Scheduler
- **GitHub Actions** cron (recommended — free, already have the repo; store secrets in repo settings) **or** Windows Task Scheduler for a purely local run.

---

## 3. Tech stack
- **Python 3.11+**, `uv` or `venv` for env
- `httpx` (async API calls), `pydantic` (config + models), `PyYAML`
- `google-genai` SDK (Gemini ranking), `sqlite3` (stdlib), `jinja2` (email template)
- `pytest` for connector/ranker tests
- Secrets via `.env` (already gitignored): API keys + SMTP creds

---

## 4. Project layout
```
job-agent/
├─ config/profile.yaml
├─ src/job_agent/
│  ├─ sources/        # adzuna.py, remotive.py, jsearch.py, ats.py, base.py
│  ├─ core/           # models.py, store.py, ranker.py, digest.py, dedup.py
│  ├─ config.py       # load + validate profile/.env
│  └─ run.py          # orchestrates one full run
├─ tests/
├─ .env.example
├─ requirements.txt
└─ .github/workflows/daily.yml   # scheduled run
```

---

## 5. Build milestones
1. **Skeleton + config** — project layout, `profile.yaml`, `.env.example`, `Job` model, SQLite store.
2. **First real source** — Adzuna connector end-to-end → print normalized jobs.
3. **Dedup + storage** — persist jobs, mark new vs seen.
4. **Ranking** — Claude-based scorer with pre-filter; store scores.
5. **Email digest** — HTML render + SMTP send of top new jobs.
6. **More sources** — Remotive, company ATS (Greenhouse/Lever), JSearch (LinkedIn coverage).
7. **Schedule** — GitHub Actions cron + secrets; first automated daily digest.
8. **Polish** — tests, dismiss/applied tracking, tune ranking prompt.

MVP = milestones 1–5 (one source, ranked, emailed). Everything after is additive.

---

## 6. Costs & accounts needed
- **Adzuna** API key (free), **RapidAPI/JSearch** key (free tier) — for LinkedIn coverage.
- **Gemini API** key from Google AI Studio (generous free tier; `gemini-2.5-flash` keeps ranking free/near-free for a daily run).
- Email: Gmail app password (free) or Resend/SendGrid free tier.

---

## 7. Key decisions to confirm before building
- LLM ranker model: **Gemini 2.5 Flash (cheap/fast)** vs 2.5 Pro (sharper). Default: Flash.
- Scheduler: **GitHub Actions** vs local Task Scheduler. Default: Actions.
- LinkedIn via **JSearch** (compliant) — OK, or do you specifically need raw LinkedIn scraping?
