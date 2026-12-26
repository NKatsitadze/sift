# The search

Reads public job posts, removes the obvious mismatches with rules, asks Gemini to judge the rest, and checks its answers in code.

```
uv run pytest                  # tests: no network, no keys
uv run job-radar --no-ai       # collect and sort by rules only
cp .env.example .env           # add a free Gemini key, then:
uv run job-radar --preview     # the same with AI scoring; nothing is remembered
```

Reports go to `reports/`: one file with the jobs, one with everything that was removed and why. Sources, limits and the profile are in `config.toml`.

| File in `src/job_radar/` | What it does |
|---|---|
| `sources/` | Reads Telegram channels, job boards and companies' own job feeds |
| `normalize.py` | Splits posts with several jobs, merges the same job from different places |
| `rules.py`, `roles.py`, `geo.py` | What is removed without AI: wrong role, too old, not open to Georgia |
| `enrich.py` | Opens job pages: still open? which countries? since when? |
| `score.py` | Asks Gemini for a structured answer and checks it. `check()` is the important part |
| `profile.py`, `report.py` | Applies the person's limits, decides the section, says why |
| `history.py`, `store.py` | Remembers what was sent, on this computer or in Postgres |
