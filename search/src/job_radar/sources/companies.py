"""Companies' own job feeds. Nothing is closer to the truth about where a job is open."""
from __future__ import annotations

import json
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import httpx
from bs4 import BeautifulSoup

from .. import geo
from ..models import OWN, UNPROVEN, Job
from ..normalize import norm_title
from .sites import _dt, plain


def _greenhouse(http, slug: str) -> list[Job]:
    data = _get(http, f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs", content="true")
    return [_job(x["absolute_url"], x["title"], plain(x.get("content")), x.get("first_published") or x["updated_at"], (x.get("location") or {}).get("name", ""))
            for x in data["jobs"]]


def _ashby(http, slug: str) -> list[Job]:
    data = _get(http, f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
    return [_job(x["jobUrl"], x["title"], x.get("descriptionPlain") or "", x["publishedAt"], _where(
        [x.get("location"), *(y.get("location") for y in x.get("secondaryLocations") or [])], x.get("workplaceType") or ("Remote" if x.get("isRemote") else "")))
        for x in data["jobs"] if x.get("isListed", True)]


def _lever(http, slug: str) -> list[Job]:
    data = _get(http, f"https://api.lever.co/v0/postings/{slug}", mode="json")
    out = []
    for x in data:
        places = x["categories"].get("allLocations") or [x["categories"].get("location")]
        text = "\n".join([x.get("descriptionPlain") or "", *(f"{y['text']}\n{plain(y['content'])}" for y in x.get("lists") or [])])
        out.append(_job(x["hostedUrl"], x["text"], text, x["createdAt"] / 1000, _where(places, x.get("workplaceType") or "")))
    return out


def _hirehive(http, slug: str) -> list[Job]:
    data = _get(http, f"https://{slug}.hirehive.com/api/v1/jobs")
    return [_job(x["hostedUrl"], x["title"], plain((x.get("description") or {}).get("html")), x["publishedDate"],
                 ", ".join(filter(None, [x.get("location"), (x.get("country") or {}).get("name")]))) for x in data["jobs"]]


def _teamtailor(http, slug: str) -> list[Job]:
    r = http.get(f"https://{slug}.teamtailor.com/jobs.rss", tries=2)
    r.raise_for_status()
    out = []
    for i in BeautifulSoup(r.content, "xml").select("item"):
        places = [", ".join(dict.fromkeys(t for t in (p.find(n) and p.find(n).get_text(strip=True) for n in ("city", "country")) if t)) for p in i.find_all("location")]
        remote = i.find("remoteStatus").get_text(strip=True) if i.find("remoteStatus") else ""
        out.append(_job(i.link.get_text(strip=True), i.title.get_text(), plain(i.description.get_text()), i.pubDate.get_text(),
                        _where(places, {"fully": "Remote", "hybrid": "Hybrid", "none": "On-site"}.get(remote, ""))))
    return out


def _workable(http, slug: str) -> list[Job]:
    """The feed repeats a job for every country it is open in."""
    data = _get(http, f"https://apply.workable.com/api/v1/widget/accounts/{slug}", details="true")
    rows = defaultdict(list)
    for x in data["jobs"]:
        rows[x["url"]].append(x)
    return [_job(url, xs[0]["title"], plain(xs[0].get("description")), xs[0]["published_on"],
                 _where([", ".join(filter(None, [x.get("city"), x.get("country")])) for x in xs], "Remote" if xs[0].get("telecommuting") else ""))
            for url, xs in rows.items()]


def _deel(http, slug: str) -> list[Job]:
    """Deel's own careers page carries every job with its full list of countries."""
    r = http.get("https://www.deel.com/careers/", tries=2)
    r.raise_for_status()
    rows = [json.loads(x) for x in re.findall(r'"attributes":(\{"ashby_id".*?"slug":"[^"]*"\})', r.text.replace('\\"', '"').replace("\\\\", "\\"))]
    if not rows:
        raise ValueError("the careers page has changed")
    out = []
    for x in rows:
        if x.get("is_listed", True):
            out.append(_job(x["external_link"].removesuffix("/application"), x["title"], "", x["ashby_published_date"], "; ".join(x["all_locations"])))
            out[-1].salary = (x.get("compensation_tier_summary") or "").replace("$$", "$")
    return out


SYSTEMS = {"greenhouse": _greenhouse, "ashby": _ashby, "lever": _lever, "hirehive": _hirehive, "teamtailor": _teamtailor, "workable": _workable, "deel": _deel}


def _get(http, url: str, **params):
    r = http.get(url, params=params, tries=2)
    r.raise_for_status()
    return r.json()


def _where(places: list[str | None], mode: str) -> str:
    names = "; ".join(dict.fromkeys(p for p in places if p))
    mode = {"onsite": "On-site", "on-site": "On-site", "unspecified": ""}.get(mode.lower(), mode.capitalize())
    return names if not mode or mode.lower() in names.lower() else f"{names} ({mode})" if names else mode


_TAIL = re.compile(r"\s+[-–]\s+(?:remote|emea|europe)\b.*$", re.I)      # "Product Designer - Remote - EMEA": the place is a field of its own


def _job(url: str, title: str, text: str, when, location: str) -> Job:
    day = _dt(when)
    return Job(source="", url=url, title=_TAIL.sub("", title.strip()), text=text.strip(), posted=day, original=day, location=location.replace(" | ", ", "), notes=[OWN])


def read(http, name: str, since: datetime):
    """The recent jobs of one company, written in config.toml as "system/slug" or "system/slug/Company Name"."""
    system, slug, *shown = name.split("/")
    for j in SYSTEMS[system](http, slug):
        if j.posted >= since:
            j.company = shown[0] if shown else slug.capitalize()
            j.source = f"company:{j.company}"
            j.ai_ok = http.ai_ok(j.url)
            yield j


def _board(http, company: str, entry: str = "") -> dict[str, list[str]]:
    """{title: [places, newest date]} from the company's own page, or {} when it can't be found under its name."""
    name = re.sub(r"[,.]? (?:inc|llc|ltd|gmbh)\b.*$", "", company.lower())
    slugs = dict.fromkeys([re.sub(r"[^a-z0-9]", "", name), re.sub(r"[^a-z0-9]+", "-", name).strip("-")])
    for system, slug in [tuple(entry.split("/")[:2])] if entry else [(system, slug) for slug in slugs if slug for system in ("greenhouse", "ashby", "lever")]:
        try:
            jobs = SYSTEMS[system](http, slug)
        except (httpx.HTTPError, RuntimeError, KeyError, TypeError, ValueError):
            continue
        if jobs:
            found = defaultdict(list)
            for j in jobs:
                found[norm_title(j.title)].append(j)
            return {t: ["; ".join(dict.fromkeys(j.location for j in js if j.location)), max(j.posted for j in js).isoformat()] for t, js in found.items()}
    return {}


def prove(http, jobs: list[Job], now: datetime, cache: dict, known: list[str] = ()) -> None:
    """Corrects a job board's place and date with what the employer's own page says.

    Done for an "Anywhere" that only We Work Remotely claims, and for the companies in config.toml.
    Company and title must both match. Without a match the job keeps its "unproven" note."""
    entries = {x.split("/")[-1].lower(): x for x in known}
    doubtful = defaultdict(list)
    for j in jobs:
        listed = j.company.lower() in entries and OWN not in j.notes
        if j.company and (listed or UNPROVEN in j.notes and geo.classify_job(j.location, j.countries) != "outside"):
            doubtful[j.company].append(j)

    def look(company: str) -> None:
        hit = cache.get(f"own:{company}")
        if not hit or now - datetime.fromisoformat(hit["at"]) > timedelta(days=1):
            hit = cache[f"own:{company}"] = {"at": now.isoformat(), "jobs": _board(http, company, entries.get(company.lower(), ""))}
        for j in doubtful[company]:
            place, day = hit["jobs"].get(norm_title(j.title), ("", ""))
            if day:     # a job board often shows an old job with a fresh date
                j.original = min(j.original or j.posted, datetime.fromisoformat(day))
            if place:
                j.location, j.countries = place, []
                j.notes = [n for n in j.notes if n != UNPROVEN] + [OWN]

    with ThreadPoolExecutor(8) as ex:
        list(ex.map(look, doubtful))
