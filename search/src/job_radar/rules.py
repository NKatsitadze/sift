"""Removes only obvious mismatches, judged mainly on the title. Anything doubtful stays in for the AI."""
from __future__ import annotations

import re
from datetime import datetime, timedelta

from . import geo
from .models import OWN, Job
from .normalize import hidden_company, norm_company
from .profile import Profile
from .roles import ROLES

# Paid by the task to train someone else's model, whatever language or stack the title names.
AI_TRAINER = re.compile(r"\bai (?:model )?(?:trainer|tutor|rater|annotator)s?\b|\bdata annotat", re.I)

REMOTE = re.compile(r"remote|удал[её]н|віддал|дистанц|worldwide|anywhere|любо[йм] (?:точк|стран)|work from home|\bwfh\b|home office|distributed team|из дома", re.I)
OFFICE = re.compile(r"on-?site|in[- ]office|\boffice\b|офис|hybrid|гибрид|relocat|релокац|переезд", re.I)
US_HEADER = re.compile(r"remote\s*[\W_]{0,4}\s*(?:in\s+(?:the\s+)?)?(?:us\b|usa\b|u\.s|united states|north america|canada|india)|\bus[- ](?:only|based|remote)|\(us\)", re.I)


def excluded(job: Job, companies: list[str]) -> bool:
    """True when the job is from a company the user blocked, also when it is only named in the title, link or an unnamed post."""
    where = " ".join([job.title, job.url, *job.links, job.text if hidden_company(job.company) else ""])
    return any(norm_company(c) == norm_company(job.company) or re.search(rf"(?<![a-z0-9]){re.escape(c)}(?![a-z0-9])", where, re.I)
               for c in companies)


def blocked_exactly(job: Job, companies: list[str]) -> bool:
    """For names typed or clicked on the website: only the same company counts, so blocking "Remote" can't hide every remote job."""
    name = norm_company(job.company)
    return bool(name) and name in {norm_company(c) for c in companies}


SIZES = [re.compile(p, re.I) for p in (
    r"(?:company|team) size\s*[:\-–]\s*(?:\d{1,4}\s*[-–]\s*)?(\d{1,6})(?![\d,+])",
    r"\b(?:we(?:'|’)?re|we are)\s+(?:(?:currently|now|still|just|only|a|an|about|around|small|tiny|lean|remote|~)\s+)*(?:team|company|startup|group)\s+of\s+(?:(?:about|around|just|only)\s+|~)?(\d{1,4})(?![\d,+]|\s*[-–]\s*\d)",
    r"\b(?:we(?:'|’)?re|we are)\s+(?:(?:currently|now|still|just|only|a|an|about|around|small|tiny|lean)\s+|~)*(\d{1,4})[- ](?:people|person|employees)\b",
    r"\bнас\s+(?:(?:сейчас|уже|пока|всего|около)\s+)*(\d{1,4})\s+человек",
)]


def company_size(job: Job) -> int:
    """The number of people the post says the company has, or 0. A "team of 5" you would join is not the company's size."""
    text = f"{job.text}\n{job.page_text}"
    return max((int(m.group(1)) for p in SIZES for m in p.finditer(text)), default=0)


# Said about the company itself. "Founding engineer experience is a plus" or "the early stage of our process" don't count.
_STAGE = r"(?:early[- ]stage|pre-?seed|seed[- ]stage|stealth(?:[- ]mode)?)"
EARLY = re.compile(
    r"report(?:s|ing)? (?:directly )?to (?:the|our) (?:co-?)?founders?\b"
    rf"|\bwe(?:'|’)?(?:re| are)(?: \w+){{0,3}} {_STAGE}\b|\b(?:is|join(?:ing)?) an? (?:\w+ )?{_STAGE} (?:\w+ ){{0,2}}(?:startup|start-up|company)\b"
    r"|для стартапа на ранней стадии|мы стартап на ранней стадии", re.I)
FOUNDERS = re.compile(r"\bwork(?:s|ing)? (?:directly |closely |side by side )*with (?:the|our) (?:co-?)?founders?\b", re.I)   # bigger companies say it too
# Only wording that says there is no open position. "Join our talent pool" is a standard footer under real jobs.
EVERGREEN = re.compile(r"(?:this is an?|submit an?|open) general application|not an? (?:active|current) (?:opening|vacancy)|кадров\w+ резерв", re.I)
EVERGREEN_TITLE = re.compile(r"no open (?:roles?|positions?)|(?:don'?t|didn'?t|can'?t|not) (?:see|find)\b.*\b(?:role|position|job|fit)|always hiring|(?:general|open|spontaneous|speculative) application|talent (?:pool|community|network)|future (?:opportunit|opening)|кадров\w+ резерв", re.I)
_US_ZONE = r"(?:\b(?:CST|PST|EST|EDT|PDT|CDT)\b|\bUS\b|\bU\.S\.|\b[Uu]nited [Ss]tates\b|\b[Nn]orth [Aa]merican?\b|\b[Pp]acific\b|\b[Ee]astern (?!Europ))"
US_HOURS = re.compile(rf"{_US_ZONE}[^.\n]{{0,20}}(?:[Tt]ime ?-?zones?|[Hh]ours|[Oo]verlap)|(?:[Tt]ime ?-?zones?|[Hh]ours|[Oo]verlap)[^.\n]{{0,20}}{_US_ZONE}")


def concerns(job: Job) -> list[str]:
    """Things worth knowing before applying, each with the post's own words."""
    text, out = f"{job.text}\n{job.page_text}", []
    if m := US_HOURS.search(text):
        line = text[text.rfind("\n", 0, m.start()) + 1:].split("\n")[0].strip()
        at = max(0, line.find(m.group(0)) - 50)
        out.append(f"Mentions US working hours: “{line[at:at + 110].strip()}”")
    if FOUNDERS.search(text) and not EARLY.search(text):
        out.append("You would work directly with the founders, so check how big the company is")
    return out


def remove_reason(job: Job, now: datetime, max_days: int = 21, person: Profile | None = None) -> str:
    """Why this job is removed, or '' to keep it."""
    if too_old(job, now, max_days):
        return f"older than {max_days} days"
    if job.is_article:
        return "not a job post"
    nearby = person is not None and person.takes(job)     # office or hybrid work in this person's own city
    title = job.title
    if AI_TRAINER.search(title):
        return "trains AI models by the task"
    if why := ROLES[person.role if person else "developer"].title_reason(job):
        return why
    if job.source.startswith("telegram:"):
        everything = f"{title}\n{job.location}\n{job.text}"
        if not REMOTE.search(everything) and OFFICE.search(everything) and "from-digest" not in job.notes and not nearby:
            return "office or hybrid only"
    if OWN in job.notes and OFFICE.search(job.location) and not REMOTE.search(f"{title}\n{job.location}") and not nearby:
        return "office or hybrid only"        # a field of the employer's own page, not a guess from the text
    if job.source == "site:hackernews":
        if not REMOTE.search(job.text) and not nearby:
            return "office or hybrid only"
        head = job.text.split("\n")[0]
        if US_HEADER.search(head) and geo.classify(head) == "outside":
            return "only open outside Europe and Georgia"
        return ""
    if geo.classify_job(job.location, job.countries) == "outside":
        return "only open outside Europe and Georgia"
    return ""


def too_old(job: Job, now: datetime, max_days: int = 21) -> bool:
    """Counts whole calendar days, so a date without a time isn't judged by the hour."""
    return (now.date() - job.earliest.astimezone(now.tzinfo).date()) > timedelta(days=max_days)
