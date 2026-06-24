# job-agent

A Python agent that searches multiple sources for jobs, ranks them by relevance to
your profile using **Gemini**, and emails you a digest of the best **new** matches
on a schedule. It only *finds and ranks* — you review and apply.

See [`PLAN.md`](PLAN.md) for the full design.

## How it works

```
profile.yaml → sources (APIs / ATS / JSearch) → dedup + store (SQLite)
            → pre-filter → Gemini ranking → email digest (SMTP)
```

Each run fetches jobs, dedups against the local SQLite DB, scores only the *new*
ones with Gemini, and emails those above your score threshold. The DB remembers
what you've seen so digests never repeat a job.

## Sources

- **Adzuna** — broad job board API (needs free key)
- **Remotive** — remote jobs, no key needed
- **JSearch (RapidAPI)** — Google-for-Jobs incl. LinkedIn/Indeed/Glassdoor coverage (needs key)
- **Company ATS** — Greenhouse / Lever / Ashby boards for companies on your watchlist

## Setup

```bash
python -m venv .venv && .venv\Scripts\activate   # Windows
pip install -e .
cp .env.example .env        # then fill in keys
```

Edit `config/profile.yaml` with your titles, keywords, locations, and résumé summary.

Required: `GEMINI_API_KEY` (from [Google AI Studio](https://aistudio.google.com/apikey)).
Optional but recommended: `ADZUNA_APP_ID`/`ADZUNA_APP_KEY`, `RAPIDAPI_KEY`, and SMTP creds.

## Run

```bash
job-agent --no-email     # print the digest to the terminal
job-agent                # fetch, rank, and email the digest
job-agent -v             # verbose logging
```

## Schedule

`.github/workflows/daily.yml` runs the agent every day at 06:00 UTC. Add your keys
as repository **Actions secrets** (Settings → Secrets and variables → Actions):
`GEMINI_API_KEY`, `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`, `RAPIDAPI_KEY`, `SMTP_HOST`,
`SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `DIGEST_FROM`, `DIGEST_TO`.

## Test

```bash
pip install pytest && pytest
```
