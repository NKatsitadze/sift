"""Readers for job sites with public feeds. Each yields jobs, and a plain string for a warning."""
from __future__ import annotations

import html
import json
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import unquote

import httpx
from bs4 import BeautifulSoup

from ..models import OWN, UNPROVEN, Job
from ..normalize import CV
from ..roles import Role

UTC = timezone.utc


def plain(markup: str | None) -> str:
    """HTML to readable text."""
    if not markup:
        return ""
    if "&lt;" in markup:
        markup = html.unescape(markup)
    s = BeautifulSoup(markup, "lxml")
    for br in s.find_all(["br", "p", "li", "div", "h1", "h2", "h3"]):
        br.append("\n")
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t\xa0]+", " ", s.get_text())).strip()


def _dt(value) -> datetime:
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, UTC)
    try:
        d = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        d = parsedate_to_datetime(str(value))
    return d if d.tzinfo else d.replace(tzinfo=UTC)


def _money(lo, hi, cur="", per="") -> str:
    if not lo and not hi:
        return ""
    return f"{'-'.join(f'{int(float(x)):,}' for x in (lo, hi) if x)} {cur or ''} {per or ''}".strip()


def _json(http, url, **kw):
    r = http.get(url, **kw)
    r.raise_for_status()
    return r.json()


def himalayas(http, since, role: Role):
    for q in role.himalayas:
        for page in range(1, 16):
            data = _json(http, "https://himalayas.app/jobs/api/search",
                         params={"q": q, "country": "Georgia", "sort": "recent", "page": page})
            rows = data.get("jobs") or []
            fresh = 0
            for x in rows:
                when = _dt(x["pubDate"])
                if when < since:
                    continue
                fresh += 1
                loc = x.get("locationRestrictions") or []
                names = [c if isinstance(c, str) else c.get("name", "") for c in loc]
                zones = x.get("timezoneRestrictions") or []
                if zones and 4 not in zones:      # the country of Georgia is UTC+4; the US state is not
                    names = ["Georgia (US)" if n == "Georgia" else n for n in names]
                yield Job(
                    source="site:himalayas", url=x.get("applicationLink") or x["guid"], title=x["title"],
                    company=x.get("companyName") or "", text=plain(x.get("description")), posted=when,   # re-listed jobs get a new date, so it isn't "original"
                    location=", ".join(names) or "Worldwide", countries=names,
                    salary=_money(x.get("minSalary"), x.get("maxSalary"), x.get("currency"), x.get("salaryPeriod")))
            if len(rows) < 20 or not fresh:
                break
        else:
            yield f"query '{q}' had more than 15 pages; the oldest were not read"


def weworkremotely(http, since, role: Role):
    base = "https://weworkremotely.com/"
    for feed in role.weworkremotely:
        r = http.get(base + feed)
        r.raise_for_status()
        for i in ET.fromstring(r.content).iter("item"):
            when = _dt(i.findtext("pubDate"))
            if when < since:
                continue
            company, _, title = (i.findtext("title") or "").partition(": ")
            countries = [re.sub(r"^[^\w(]+", "", c).strip() for c in (i.findtext("country") or "").split(",") if c.strip()]
            loc = ", ".join(filter(None, [i.findtext("region"), i.findtext("country")]))
            url = i.findtext("link") or i.findtext("guid")
            yield Job(source="site:weworkremotely", url=url, title=title or company, company=company if title else "",
                            text=plain(i.findtext("description")), posted=when, original=when,
                            location=loc, countries=countries, notes=[UNPROVEN])


def jobicy(http, since, role: Role):
    base = "https://jobicy.com/api/v2/remote-jobs"
    for p in role.jobicy:
        r = http.get(base, params={"count": 100, **p})
        if r.status_code in (400, 404):   # the site answers "no jobs for this filter" this way
            continue
        r.raise_for_status()
        for x in r.json().get("jobs") or []:
            when = _dt(x["pubDate"])
            if when >= since:
                yield Job(
                    source="site:jobicy", url=x["url"], title=html.unescape(x["jobTitle"]),
                    company=html.unescape(x["companyName"]), text=plain(x.get("jobDescription")), posted=when,
                    original=when, location=x.get("jobGeo") or "",
                    salary=_money(x.get("salaryMin"), x.get("salaryMax"), x.get("salaryCurrency"), x.get("salaryPeriod")))


def workingnomads(http, since, role: Role):
    for x in _json(http, "https://www.workingnomads.com/api/exposed_jobs/"):
        when = _dt(x["pub_date"])
        if when >= since:
            yield Job(source="site:workingnomads", url=x["url"], title=x["title"], company=x["company_name"],
                           text=plain(x["description"]), posted=when, original=when, location=x.get("location") or "")


def remoteok(http, since, role: Role):
    for x in _json(http, "https://remoteok.com/api")[1:]:
        when = _dt(x["date"])
        if when >= since:
            yield Job(source="site:remoteok", url=x["url"], title=html.unescape(x["position"]),
                           company=html.unescape(x["company"]), text=plain(x.get("description")), posted=when,
                           original=when, location=x.get("location") or "", ai_ok=False,
                           salary=_money(x.get("salary_min"), x.get("salary_max"), "USD", "year"))


def hackernews(http, since, role: Role):
    hits = _json(http, "https://hn.algolia.com/api/v1/search_by_date",
                 params={"tags": "story,author_whoishiring", "hitsPerPage": 10})["hits"]
    threads = [h for h in hits if "who is hiring" in h["title"].lower()][:2]
    for t in threads:
        for c in _json(http, f"https://hn.algolia.com/api/v1/items/{t['objectID']}")["children"]:
            if not c.get("text"):
                continue
            when = _dt(c["created_at"])
            if when < since:
                continue
            text = plain(c["text"].replace("<p>", "<br>"))
            head = text.split("\n")[0]
            page = f"https://news.ycombinator.com/item?id={c['id']}"
            links = [a["href"] for a in BeautifulSoup(c["text"], "lxml").select("a[href]")]
            yield Job(source="site:hackernews", url=page, post_url=page, title=head[:200],
                           company=head.split("|")[0].strip()[:60], text=text, posted=when, original=when, links=links,
                           is_article=bool(CV.search(text[:600])))
    if not threads:
        yield "no hiring thread found"


def _named(title: str) -> Job:
    return Job(source="", url="", title=title, text="", posted=datetime.now(UTC))


def awork(http, since, role: Role):
    """Jobs in Georgia. The site map names every job, so only fitting pages are opened."""
    r = http.get("https://awork.ge/sitemap-vacancy.xml")
    r.raise_for_status()
    rows = re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)", r.text)
    if not rows:
        yield "its site map is empty or has changed"
    for url, day in rows:
        if _dt(day) < since or role.title_reason(_named(unquote(url).rsplit("/", 1)[-1].replace("-", " "))):
            continue
        page = BeautifulSoup(http.get(url).text, "lxml")
        company, _, title = (page.title.get_text(strip=True) if page.title else "").rpartition(" - ")
        text = page.body.get_text("\n", strip=True) if page.body else ""
        text = text[max(0, text.find("დეტალები")):].split("მსგავსი ვაკანსიები")[0]      # between "Details" and "Similar jobs"
        yield Job(source="site:awork", url=url, title=title, company=company, text=text, posted=_dt(day), location="Tbilisi, Georgia" if "თბილისი" in text else "Georgia")


_EPAM_SENIOR = re.compile(r"\b(?:lead|principal|chief|director|head|manager|architect|intern|trainee|junior)\b", re.I)


def epam(http, since, role: Role):
    """EPAM's own job pages. The site map has thousands, so only new ones with a clearly fitting title are opened, and only those open to Georgia are kept."""
    r = http.get("https://careers.epam.com/sitemap.xml.gz")
    r.raise_for_status()
    rows = re.findall(r"<loc>([^<]*/en/vacancy/[^<]+)</loc>\s*<lastmod>([^<]+)", r.text)
    if not rows:
        yield "its site map is empty or has changed"
    urls = []
    for url, day in rows:
        title = re.sub(r"-blt\w+$", "", url.rsplit("/", 1)[-1]).replace("-", " ")
        if _dt(day) >= since and role.core.search(title) and not _EPAM_SENIOR.search(title) and not role.title_reason(_named(title)):
            urls.append(url)

    def read(url: str) -> Job | None:
        try:
            page = http.get(url, tries=2)
        except (httpx.HTTPError, RuntimeError):
            return None
        for s in BeautifulSoup(page.text, "lxml").find_all("script", type="application/ld+json"):
            x = json.loads(s.string or "{}", strict=False)
            if x.get("@type") == "JobPosting":
                places = [p["name"] for p in x.get("applicantLocationRequirements") or []]
                mode = "Remote" if x.get("jobLocationType") == "TELECOMMUTE" else "Hybrid"
                day = _dt(x["datePosted"])
                return Job(source="site:epam", url=url, title=x["title"], company="EPAM", text=plain(x["description"]), posted=day, original=day,
                           location=f"{'; '.join(places)} ({mode})", notes=[OWN]) if "Georgia" in places else None
        return None      # a closed job leads to the job list

    with ThreadPoolExecutor(3) as ex:
        yield from filter(None, ex.map(read, urls))


SITES = {f.__name__: f for f in (himalayas, weworkremotely, jobicy, workingnomads, remoteok, hackernews, awork, epam)}
