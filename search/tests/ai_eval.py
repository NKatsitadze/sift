"""Scores ~36 labelled jobs with the real model: uv run python tests/ai_eval.py"""
import json
import tomllib
from collections import Counter

from recall import labelled, why

from job_radar.cli import ROOT, load_key
from job_radar.models import Job
from job_radar.profile import Profile
from job_radar.report import place
from job_radar.rules import excluded
from job_radar.score import Gemini, score

cfg = tomllib.loads((ROOT / "config.toml").read_text())
c, person = cfg["ai"], Profile.read(cfg["profile"])
rows = [(x["label"], Job.from_dict(x["job"])) for x in labelled()]
rows = [(l, j) for l, j in rows if not why(j) and j.ai_ok and not excluded(j, cfg["search"]["developer"]["exclude_companies"])]
pick = [r for r in rows if r[0] == "good"] + [r for r in rows if r[0] == "ok"][:8] + [r for r in rows if r[0] == "no"][:12]
ai = Gemini(load_key(), c["model"], c["requests_per_minute"], 12)
print(score([j for _, j in pick], ai, person.text, c["batch"], ROOT / "state/scores.json") or "all scored", "| requests:", ai.used)
for _, j in pick:
    person.judge(j)
print(Counter((l, place(j)[0] or place(j)[1]) for l, j in pick))
for l, j in pick:
    v = j.verdict
    print(f"{l:4} {v['fit']:>3} {place(j)[0] or 'REMOVED ' + place(j)[1]:15} {v['role'][:12]:12} {v['georgia']:7} {j.title[:45]} @{j.company[:14]} | {v['reason'][:90]}")
