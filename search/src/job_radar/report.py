"""Sorts jobs into sections and writes the report."""
from __future__ import annotations

from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from .models import UNPROVEN, Job
from .roles import GONE, PUT_LOWER, WEAK
from .rules import EARLY, EVERGREEN, EVERGREEN_TITLE, company_size, concerns

PARTIAL = "partial fit"
TINY = 10   # companies up to this size go to "Lower priority"
BEST, CHECK, LOWER = "Best matches", "Check location", "Lower priority"


def rejected(job: Job) -> tuple[bool, str]:
    """(True, reason) when the AI says this isn't a job for this person at all."""
    v, why = job.verdict, ""
    if v["scored"]:
        if v["role"] in GONE:
            why = GONE[v["role"]]
        elif v["role"] in WEAK and v["fit"] < 50:
            why = WEAK[v["role"]]
        elif v["work_mode"] in ("hybrid", "office") and not v.get("local"):
            why = "AI: office or hybrid"
    return bool(why), why


def place(job: Job) -> tuple[str, str]:
    """(section, removal reason). Exactly one of the two is set."""
    v = job.verdict
    if job.page_state == "closed":
        return "", "closed"
    gone, why = rejected(job)
    if gone:
        return "", why
    if v["georgia"] == "outside":
        return "", "only open outside Europe and Georgia"
    if (v["georgia"] == "europe" or v.get("against") or v["blocker"]
            or v["role"] in PUT_LOWER or v["fit"] < 50 or tiny(job) or early(job) or evergreen(job)):
        return LOWER, ""
    return (BEST if v["georgia"] == "yes" and v["scored"] and not unconfirmed(job) else CHECK), ""


def unconfirmed(job: Job) -> bool:
    """The job's page refused us and nothing but the post's own words says where it is open."""
    return UNPROVEN in job.notes or "unread" in job.notes and not job.countries


def tiny(job: Job) -> bool:
    return 0 < company_size(job) <= TINY


def age(job: Job, now: datetime) -> int:
    return max(0, (now.date() - job.earliest.astimezone(now.tzinfo).date()).days)


def order(jobs: list[Job], now: datetime) -> list[Job]:
    """Better fit first in steps of 10 points, and newest first within a step."""
    return sorted(jobs, key=lambda j: (-(j.verdict["fit"] // 10), age(j, now)))


def early(job: Job) -> bool:
    return EARLY.search(f"{job.text}\n{job.page_text}") is not None


def evergreen(job: Job) -> bool:
    return EVERGREEN_TITLE.search(job.title) is not None or EVERGREEN.search(f"{job.text}\n{job.page_text}") is not None


def warnings(job: Job, section: str) -> list[str]:
    """Everything to check before applying, one short sentence each."""
    unread = []
    if UNPROVEN in job.notes and job.verdict["georgia"] == "yes":
        unread = ["Only We Work Remotely says it's open worldwide, and it is often wrong. Check the company's own page"]
    elif "unread" in job.notes:
        host = urlsplit(job.url).netloc.lower().removeprefix("www.")
        unread = [f"May already be closed: {host} doesn't let us open its pages. Check that it's still open"
                  + ("" if job.countries else " and where you can work from")]
    blocker = [job.verdict["blocker"]] if job.verdict["blocker"] and section != LOWER else []
    return [*(why_lower(job).split("; ") if section == LOWER else []), *blocker, *unread, *concerns(job)]


def why_lower(job: Job) -> str:
    v, out = job.verdict, []
    if early(job):
        out.append("looks like an early-stage startup")
    if evergreen(job):
        out.append("collects CVs for later, not one open position")
    if tiny(job):
        out.append(f"very small company (about {company_size(job)} people)")
    if v["georgia"] == "europe":
        listed = v.get("listed_for")
        out.append(f"listed for {listed} on LinkedIn, so probably only for people there" if listed else "EU or specific European countries")
    out += v.get("against", [])
    if v["blocker"]:
        out.append(v["blocker"])
    if PUT_LOWER.get(v["role"], PARTIAL) != PARTIAL:
        out.append(PUT_LOWER[v["role"]])
    return "; ".join(out) or PARTIAL


def _entry(job: Job, now: datetime, section: str) -> str:
    v = job.verdict
    facts = [f"{age(job, now)}d old" + ("" if job.original else " (original date unknown)")]
    if v["scored"]:
        facts.insert(0, f"fit {v['fit']}")
        if v["role"] == "fullstack":
            facts.append(f"full stack, ~{v['frontend_share']}% frontend")
        else:
            facts.append(v["role"].replace("_", " "))
    else:
        facts.insert(0, "not scored by AI")
    if v["years_min"] > 0:
        facts.append(f"{v['years_min']}+ years")
    if v.get("salary") or job.salary:
        facts.append((v.get("salary") or job.salary)[:60])
    if job.page_state != "open":
        facts.append("still in Himalayas' feed" if "site:himalayas" in (job.sources or [job.source]) else "couldn't confirm it's open")
    where = " ".join((job.location or ", ".join(job.countries) or "not stated").split())
    if section == LOWER:
        return f"- [{job.title}]({job.url}) - {job.company or 'company not named'} - {why_lower(job)} - {', '.join(facts[:2])}"
    return (f"### [{job.title}]({job.url})\n**{job.company or 'Company not named'}** | {' | '.join(facts)}\n\n"
            + ("**Now open to Georgia.** You saw an earlier version limited to other countries.\n\n" if "resent" in job.notes else "")
            + (f"{v['reason']}\n\n" if v["reason"] else "")
            + f"Location: {where[:160]}{'...' if len(where) > 160 else ''}  \nFound in: {', '.join(s.split(':')[1] for s in job.sources or [job.source])}"
            + (f" ([post]({job.post_url}))" if job.post_url and job.post_url != job.url else "") + "\n")


def write(folder: Path, now: datetime, shown: dict[str, list[Job]], removed: list[tuple[Job, str]],
          coverage: list[str], warnings: list[str]) -> tuple[Path, Path]:
    folder.mkdir(parents=True, exist_ok=True)
    stamp = now.strftime("%Y-%m-%d_%H%M")
    main, gone = folder / f"{stamp}_jobs.md", folder / f"{stamp}_removed.md"
    counts = Counter(r for _, r in removed)
    out = [f"# Jobs, {now:%d %B %Y}", "", " | ".join(f"{s}: **{len(shown[s])}**" for s in (BEST, CHECK, LOWER)), ""]
    if warnings:
        out += ["**Warnings**", *[f"- {w}" for w in warnings], ""]
    for s in (BEST, CHECK, LOWER):
        out += [f"## {s} ({len(shown[s])})", "", *([_entry(j, now, s) for j in shown[s]] or ["None today."]), ""]
    out += ["## Removed", "", *[f"- {r}: {n}" for r, n in counts.most_common()], "", f"Full list: {gone.name}", "",
            "## Sources read", "", *[f"- {c}" for c in coverage]]
    lines = ["# Removed jobs", ""]
    for reason, n in counts.most_common():
        lines += [f"## {reason} ({n})", "", *[f"- [{j.title}]({j.url}) - {j.company or '?'} - {' '.join(j.location.split())[:80] or 'no location'} - {age(j, now)}d"
                                              for j, r in removed if r == reason], ""]
    for path, content in ((gone, lines), (main, out)):
        tmp = path.with_suffix(".tmp")
        tmp.write_text("\n".join(content))
        tmp.replace(path)
    return main, gone
