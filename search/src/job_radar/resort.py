"""Scores the jobs still waiting in someone's list again after they changed their profile.

A profile says nothing about where a job is open, so the location answer from the first time stays."""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from . import geo, report
from .models import Job
from .profile import Profile
from .roles import PUT_LOWER, ROLES
from .score import score

NO_FIT = "no longer fits your profile"
# Lines that depended on the profile and are decided anew. Every other reason stays.
_PROFILE = re.compile(rf"^(?:\d+\+ years|staff or lead|junior level|senior level|pays less than your minimum|{'|'.join(PUT_LOWER.values())}|{NO_FIT})$", re.I)
_LANGUAGE = re.compile(r"fluen|native|speak|language|proficien", re.I)
_NOTE = re.compile(r"^(?:Mentions US working hours|You would work directly|The job page couldn|May already be closed|Only We Work Remotely)")
_EUROPE = re.compile(r"^(?:EU or specific European|listed for )")


def rebuild(row: dict) -> Job:
    """The job as far as the website still knows it."""
    j = row["jobs"]
    return Job(source=(j["sources"] or [""])[0], sources=j["sources"], url=j["url"], title=j["title"], company=j["company"], location=j["location"],
               salary=j["salary"], text=j["description"], posted=datetime.fromisoformat(j["posted_on"]).astimezone())


def again(row: dict, job: Job, person: Profile) -> dict:
    """The new section, score and reasons for one job that was just scored."""
    v, old = job.verdict, row["section"]
    lines = [x for x in row["caution"].split("\n") if x]
    notes = [x for x in lines if _NOTE.match(x)]
    stay = [x for x in lines if x not in notes and not _PROFILE.match(x) and not _LANGUAGE.search(x)] if old == "lower" else []
    before = {"best": "yes", "check": "unclear"}.get(old) or ("europe" if any(_EUROPE.match(x) for x in stay) else v["georgia"])
    if before == "outside":                 # shown once, so it stays visible
        before = "unclear"
    v["georgia"] = before
    person.judge(job)
    new = list(v["against"])
    if v["blocker"] and _LANGUAGE.search(v["blocker"]):
        new.append(v["blocker"])
    elif v["blocker"] and old != "lower":
        notes.insert(0, v["blocker"])       # worth knowing, but it doesn't move the job
    gone, _ = report.rejected(job)
    if gone:
        new.append(NO_FIT)
    elif v["role"] in PUT_LOWER:
        new.append(PUT_LOWER[v["role"]])
    elif v["fit"] < 50:
        new.append("partial fit")
    if stay or new:
        section = "lower"
    elif old != "lower":
        section = old
    else:
        sure = before == "yes" and geo.classify(job.location) == "yes" and not any(x.startswith(("The job page", "May already be closed", "Only We Work")) for x in notes)
        section = "best" if sure else "check"
    known = {x.lower() for x in stay}
    return {"id": row["id"], "section": section, "fit": v["fit"], "role": v["role"], "frontend_share": v["frontend_share"], "years_min": min(v["years_min"], 50),
            "reason": v["reason"][:400], "caution": "\n".join([*stay, *(x for x in new if x.lower() not in known), *notes])[:400]}


def resort(rows: list[dict], person: Profile, ai, batch: int, cache: Path, log=print) -> tuple[list[dict], str]:
    """(changes to save, warning). Jobs the AI could not score this time are left as they are."""
    pairs = [(row, rebuild(row)) for row in rows]
    warning = score([j for _, j in pairs], ai, person.text, batch, cache, log, ROLES[person.role])
    return [again(row, job, person) for row, job in pairs if job.verdict["scored"]], warning
