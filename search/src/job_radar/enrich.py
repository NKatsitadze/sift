"""Opens job pages to learn the full country list, the original date, and whether the job is still open."""
from __future__ import annotations

import json
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

import httpx
from bs4 import BeautifulSoup

from . import geo
from .models import OWN, Job
from .normalize import APPLY, clean_url, keys
from .sources.sites import plain

NO_FETCH = re.compile(r"(?:^|\.)(?:himalayas\.app|djinni\.co|linkedin\.com|lnkd\.in|t\.me|telegram\.me|docs\.google\.com|forms\.gle)$", re.I)
CLOSED = re.compile(
    r"no longer (?:accepting applications|available|open|active)\b|(?:position|job|role|vacancy|posting|opening) (?:has been|is|was) (?:now )?(?:filled|closed|expired|archived|removed)"
    r"|(?:job|posting) (?:has )?expired|applications? (?:are|is) (?:now )?closed|job (?:was )?not found|couldn'?t find (?:that|this|the) (?:job|page|posting)"
    r"|вакансия (?:закрыта|в архиве|не найдена|неактивна)|вакансі[яю] (?:закрит|неактивн|в архіві)|konnten diesen job nicht finden", re.I)
CHALLENGE = re.compile(r"just a moment|attention required|security check|verify you are human|access denied|captcha", re.I)


BANNED = re.compile(r"\bblocked\b|access denied|forbidden|too many requests|rate limit", re.I)
GIVE_UP = 4   # refusals in a row before a site is left alone for the rest of the run


def page_state(status: int, asked: str, final: str, title: str, body: str, valid_through: datetime | None, now: datetime) -> str:
    """open, closed or blocked. Only clear evidence counts as closed."""
    if status in (404, 410):
        return "closed"
    if status != 200 or CHALLENGE.search(title) or (len(body) < 400 and BANNED.search(body)):
        return "blocked"
    if valid_through and valid_through < now:
        return "closed"
    if CLOSED.search(title) or CLOSED.search(body[:6000]):
        return "closed"
    a, f = urlsplit(asked), urlsplit(final)
    if a.netloc.lower().removeprefix("www.") == f.netloc.lower().removeprefix("www."):
        if "error=true" in f.query:
            return "closed"
        slug = a.path.rstrip("/").rsplit("/", 1)[-1]
        if len(slug) > 5 and slug.lower() not in final.lower() and len(f.path.rstrip("/")) < len(a.path.rstrip("/")):
            return "closed"   # sent back to the general job list
    return "open"


def _job_ld(soup: BeautifulSoup) -> dict:
    for tag in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(tag.string or "", strict=False)
        except ValueError:
            continue
        stack = [data]
        while stack:
            x = stack.pop()
            if isinstance(x, list):
                stack += x
            elif isinstance(x, dict):
                if "JobPosting" in str(x.get("@type")):
                    return x
                stack += x.get("@graph") or []
    return {}


def _date(value) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _places(value) -> list[str]:
    out = []
    for x in value if isinstance(value, list) else [value]:
        if isinstance(x, str):
            out.append(x)
        elif isinstance(x, dict):
            name = x.get("name") or ""
            if isinstance(name, dict):
                name = name.get("name", "")
            if x.get("@type") == "State":      # "GA" is a US state here, not the country Gabon
                name = "Georgia (US)" if name.lower() == "georgia" else f"State of {name}" if geo.CODE.fullmatch(name) else name
            if name:
                out.append(name)
    return geo.names(out)


def read_page(http, job: Job, now: datetime) -> None:
    """Fills in page_state, countries, original date and (when allowed) page text. Never raises."""
    host = urlsplit(job.url).netloc.lower()
    if NO_FETCH.search(host):
        job.page_state = "blocked"
        return
    try:
        m = re.match(r"https://apply\.workable\.com/([\w-]+)/j/(\w+)", job.url)
        if m:
            return _workable(http, job, *m.groups())
        if not http.allowed(job.url):
            job.page_state = "blocked"
            return
        r = http.get(job.url, tries=2)
        soup = BeautifulSoup(r.text, "lxml")
        ld = _job_ld(soup)
        title = soup.title.get_text(" ", strip=True) if soup.title else ""
        for t in soup(["script", "style", "noscript"]):
            t.decompose()
        body = re.sub(r"\s+", " ", soup.get_text(" "))
        until = _date(ld.get("validThrough"))
        job.page_state = page_state(r.status_code, job.url, str(r.url), title, body, until, now)
        if job.page_state != "open":
            return
        found = _places(ld.get("applicantLocationRequirements") or [])
        if found and OWN not in job.notes:        # the employer already told us
            job.countries = found
        day = _date(ld.get("datePosted"))
        if day and day <= now:
            job.original = min(job.original, day) if job.original else day
        org = ld.get("hiringOrganization")
        if not job.company and isinstance(org, dict):
            job.company = str(org.get("name") or "")[:60]
        if len(job.text) < 1200 and http.ai_ok(str(r.url)):
            job.page_text = (plain(ld.get("description")) or body)[:4000]
    except (httpx.HTTPError, RuntimeError, ValueError, AssertionError):
        job.page_state = "blocked"


def _workable(http, job: Job, account: str, code: str) -> None:
    r = http.get(f"https://apply.workable.com/api/v2/accounts/{account}/jobs/{code}", tries=2)
    if r.status_code in (404, 410):
        job.page_state = "closed"
        return
    if r.status_code != 200:
        job.page_state = "blocked"
        return
    d = r.json()
    job.page_state = "closed" if d.get("state") not in (None, "published") else "open"
    names = [x.get("country") for x in d.get("locations") or [d.get("location") or {}] if x.get("country")]
    # Workable often lists only the company's own office here, so it can confirm Georgia but never rule it out.
    if d.get("remote") and geo.classify(", ".join(names)) == "yes":
        job.countries = names
    day = _date(d.get("published"))
    if day:
        job.original = min(job.original, day) if job.original else day


def read_pages(http, jobs: list[Job], now: datetime, cache: dict | None = None) -> None:
    """Reads different sites at the same time, but each single site one page at a time.

    Going faster got us blocked by a site once. A site that keeps refusing is left alone.

    `cache` keeps what a page said, so runs on the same day don't ask again. Older notes are used only when the site refuses.
    """
    cache = {} if cache is None else cache
    by_host = defaultdict(list)
    for j in jobs:
        hit = cache.get(j.url)
        if hit and now - datetime.fromisoformat(hit["at"]) < timedelta(days=1):
            _apply(j, hit)
        else:
            by_host[urlsplit(j.url).netloc.lower()].append(j)

    def lane(group: list[Job]) -> None:
        refused = 0
        for j in group:
            if refused >= GIVE_UP:
                j.page_state = "blocked"
                continue
            read_page(http, j, now)
            refused = refused + 1 if j.page_state == "blocked" else 0

    lanes = list(by_host.values())
    if lanes:
        with ThreadPoolExecutor(min(len(lanes), 60)) as ex:
            list(ex.map(lane, lanes))
    for g in by_host.values():
        for j in g:
            if j.page_state != "blocked":     # a block may be temporary: try again next time
                cache[j.url] = {"at": now.isoformat(), "state": j.page_state, "countries": j.countries, "company": j.company,
                                "original": j.original.isoformat() if j.original else None, "text": j.page_text}
            elif hit := cache.get(j.url):         # refused today, but the site told us something earlier
                _apply(j, hit)
                if hit["state"] != "closed":      # it may have closed since then
                    j.page_state = "blocked"


def note_unread(jobs: list[Job]) -> list[str]:
    """Marks jobs whose page we asked for but a site refused, and returns a warning per site that refused every time."""
    by_host = defaultdict(list)
    for j in jobs:
        host = urlsplit(j.url).netloc.lower().removeprefix("www.")
        if j.page_state in ("open", "closed", "blocked") and not NO_FETCH.search(host):
            by_host[host].append(j)
            if j.page_state == "blocked" and "unread" not in j.notes:
                j.notes.append("unread")
    return [f"{host}: refused to show its job pages ({len(g)}), so closed or limited jobs there are harder to spot"
            for host, g in sorted(by_host.items()) if len(g) >= 3 and all(j.page_state == "blocked" for j in g)]


def _apply(job: Job, hit: dict) -> None:
    job.page_state, job.page_text = hit["state"], hit["text"]
    if OWN not in job.notes:
        job.countries = geo.names(hit["countries"]) or job.countries
    job.company = job.company or hit["company"]
    if hit["original"]:
        day = datetime.fromisoformat(hit["original"])
        job.original = min(job.original, day) if job.original else day


ARTICLE_HOSTS = ("telegra.ph", "te.legra.ph", "graph.org")   # one Telegram service under three addresses


def article_link(html: str) -> tuple[str, str]:
    """(apply link, text) of a Telegraph article. Many channels put the real link inside such a page."""
    body = BeautifulSoup(html, "lxml").select_one("article")
    if not body:
        return "", ""
    links = [(a.get_text(" ", strip=True), clean_url(a["href"])) for a in body.select("a[href]") if a["href"].startswith("http")]
    links = [(label, url) for label, url in links if urlsplit(url).netloc.lower() not in ARTICLE_HOSTS]
    inside_telegram = re.compile(r"^https?://(?:t|telegram)\.me/", re.I)
    for a in body.select("a[href]"):
        if inside_telegram.match(a["href"]) and not APPLY.search(a.get_text()):
            a.decompose()     # the channel's name, such as "Work from anywhere", would read like a fact about the job
    best = next((u for label, u in links if APPLY.search(label)), "") or next((u for _, u in links if not inside_telegram.match(u)), "")
    return best, re.sub(r"\s+", " ", body.get_text(" ")).strip()


def follow_articles(http, jobs: list[Job], now: datetime, cache: dict | None = None) -> None:
    """Replaces a Telegraph link with the apply link inside it, or with the Telegram post when there is none.

    Some networks can't open telegra.ph, and an article that opens says nothing about the job still being open."""
    cache = {} if cache is None else cache
    hosts = ["telegra.ph", "graph.org"]
    for j in jobs:
        parts = urlsplit(j.url)
        if parts.netloc.lower() not in ARTICLE_HOSTS:
            continue
        key, link, text = f"article:{parts.path}", "", ""
        if key in cache:
            link, text = cache[key]["link"], cache[key]["text"]
        while hosts and key not in cache:
            try:
                r = http.get(f"https://{hosts[0]}{parts.path}", tries=2)
            except (httpx.HTTPError, RuntimeError):
                hosts.pop(0)      # this address doesn't work from here: use the other one from now on
                continue
            if r.status_code == 200:
                link, text = article_link(r.text)
                cache[key] = {"at": now.isoformat(), "link": link, "text": text}
            break
        j.aliases = sorted(keys(j))      # stay recognisable as the job that was sent under the old link
        j.links = [u for u in j.links if urlsplit(u).netloc.lower() not in ARTICLE_HOSTS]
        j.url = link or j.post_url
        j.page_state = "unchecked"
        if len(j.text) < 1200:
            j.page_text = text[:4000]


def needs_page(job: Job) -> bool:
    """True when the listing alone can't tell us where the job is open, or says too little."""
    return geo.classify_job(job.location, job.countries) == "unclear" or len(job.text) < 500
