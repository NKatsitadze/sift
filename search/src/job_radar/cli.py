"""job-radar: collect, filter, score and report."""
from __future__ import annotations

import argparse
import json
import os
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

from . import report
from .enrich import follow_articles, needs_page, note_unread, read_pages
from .history import History
from .http import Http
from .models import Job
from .normalize import link_key, merge, norm_title, split_post
from .profile import Profile
from .resort import resort
from .roles import ROLES, Role
from .rules import blocked_exactly, excluded, remove_reason
from .score import Gemini, recheck, score
from .sources import companies
from .sources.sites import SITES
from .sources.telegram import fetch
from .store import RemoteHistory, Store

ROOT = Path(__file__).resolve().parents[2]


def collect(http, search: dict, since: datetime, role: Role = ROLES["developer"]) -> tuple[list[Job], list[str], list[str]]:
    """Reads every source at the same time. One broken source never stops the others."""
    def one(name: str):
        kind, key = name.split(":")
        found: dict[str, Job] = {}
        warns: list[str] = []
        try:
            if kind in ("site", "company"):
                for x in SITES[key](http, since, role) if kind == "site" else companies.read(http, key, since):
                    if isinstance(x, str):
                        warns.append(x)
                    else:
                        found[x.url] = x
                jobs, warn = list(found.values()), "; ".join(warns)
            else:
                posts, warn = fetch(http, key, since)
                jobs = [j for p in posts for j in split_post(key, p)]
            return name, jobs, warn
        except Exception as e:   # noqa: BLE001 - reported as a warning
            return name, list(found.values()), f"failed: {type(e).__name__}: {e}"[:200]

    names = [f"telegram:{c}" for c in search["telegram"]] + [f"site:{s}" for s in search["sites"]] + [f"company:{s}" for s in search.get("companies", [])]
    jobs, coverage, warnings = [], [], []
    with ThreadPoolExecutor(len(names)) as ex:
        for name, found, warn in ex.map(one, names):
            jobs += found
            first = min((j.posted for j in found), default=None)
            coverage.append(f"{name.split(':')[1]}: {len(found)} listings" + (f", back to {first:%d %b}" if first else ""))
            if kind_is_site(name) and name not in ("site:epam", "site:awork") and first and first - since > timedelta(days=2) and not warn:
                warn = f"its feed only reaches back to {first:%d %b}, so older jobs there may be missing"
            if warn or not found and not name.startswith("company:"):      # a company without new jobs is normal
                warnings.append(f"{name.split(':')[1]}: {warn or 'no listings found'}")
    return jobs, coverage, warnings


def kind_is_site(name: str) -> bool:
    return name.startswith("site:")


def pipeline(jobs: list[Job], history: History, now: datetime, cfg: dict, person: Profile, http, ai, cache: Path, pages: dict | None = None, log=print):
    """Everything between collecting and writing. Returns (shown by section, removed, warnings)."""
    days = cfg["max_age_days"]
    profile, never = person.text, cfg["search"][person.role].get("exclude_companies", [])
    removed: list[tuple[Job, str]] = []

    def sift(items):
        keep = []
        for j in items:
            why = "company you blocked" if excluded(j, never) or blocked_exactly(j, list(person.blocked_companies)) else remove_reason(j, now, days, person)
            why = why or ("already sent" if history.was_sent(j, report_geo(j)) else "")
            why = why or ("AI: turned down before" if history.was_rejected(j, profile) else "")
            removed.append((j, why)) if why else keep.append(j)
        return keep

    keep = sift(merge(jobs))
    log(f"{len(jobs)} listings, {len(keep)} left after the rules")
    if http:
        pages = {} if pages is None else pages
        follow_articles(http, keep, now, pages)
        companies.prove(http, keep, now, pages, cfg["search"][person.role].get("companies", []))
        keep = sift(merge(keep))    # the real link can show that two posts are the same job
        read_pages(http, [j for j in keep if needs_page(j)], now, pages)
        # Pages can reveal an older date, a full country list or the company name, so merge and sift again.
        keep = sift(merge(keep))
        closed = [j for j in keep if j.page_state == "closed"]
        removed += [(j, "closed") for j in closed]
        keep = [j for j in keep if j.page_state != "closed"]
    log(f"{len(keep)} left after reading job pages; scoring")
    refused: list[str] = []
    warn = score(keep, ai, profile, cfg["ai"]["batch"], cache, log, ROLES[person.role])
    for j in keep:
        person.judge(j)
    if http:
        read_pages(http, [j for j in keep if j.page_state == "unchecked" and report.place(j)[0]], now, pages)
        keep = sift(keep)   # the still-open check can also reveal an older original date
        for j in keep:
            recheck(j)
            person.judge(j)
        refused = note_unread(keep)
    shown = {report.BEST: [], report.CHECK: [], report.LOWER: []}
    for j in keep:
        section, why = report.place(j)
        if section and history.seen(j) == "europe":
            if j.verdict["georgia"] == "yes":
                j.notes.append("resent")
            else:
                section, why = "", "already sent"
        shown[section].append(j) if section else removed.append((j, why))
    return {s: report.order(v, now) for s, v in shown.items()}, removed, [w for w in [warn, *refused] if w]


def remember_first_seen(jobs: list[Job], file: Path, now: datetime) -> None:
    """Sites re-list old jobs with today's date. The day we first saw the link shows how old a job at least is."""
    seen = json.loads(file.read_text()) if file.exists() else {}
    for j in jobs:
        if not link_key(j.url) or "shared-link" in j.notes:
            continue
        k = f"{link_key(j.url)}|{norm_title(j.title)}"      # a company's one careers page announces many different jobs
        first = datetime.fromisoformat(seen.setdefault(k, min(j.earliest, now).isoformat()))
        if first < j.earliest:
            j.original = first
        elif j.earliest < first:
            seen[k] = j.earliest.isoformat()
    cutoff = (now - timedelta(days=365)).isoformat()
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps({k: at for k, at in seen.items() if at > cutoff}))


def report_geo(job: Job) -> str:
    from .geo import classify_job
    return classify_job(job.location, job.countries)


def load_key(name: str = "GEMINI_API_KEY") -> str:
    if os.environ.get(name):
        return os.environ[name]
    env = ROOT / ".env"
    for line in env.read_text().splitlines() if env.exists() else []:
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip().strip("\"'")
    return ""


def search(person: Profile, history: History, cfg: dict, http, ai, a, now: datetime, folder: Path, store: Store | None = None, user: str = "") -> None:
    """One complete search for one person: their sources, rules, scores, history and list."""
    since = now - timedelta(days=cfg["max_age_days"] + 1)
    last, changed = history.last_run(), not history.searched(person.mark)
    full = not last or a.full or changed or history.full_due(now, cfg["full_every_days"])
    if not full:
        since = max(since, min(now - timedelta(days=cfg["recheck_days"]), last - timedelta(days=1)))
    print(f"Reading sources since {since:%d %b}{' (new or changed profile)' if changed else ' (the weekly look at everything)' if full and not a.full else ''}...")
    jobs, coverage, warnings = collect(http, cfg["search"][person.role], since, ROLES[person.role])
    if not jobs:
        raise RuntimeError("Nothing could be read. " + "; ".join(warnings))
    remember_first_seen(jobs, ROOT / "state/first_seen.json", now)
    page_file, scores = ROOT / "state/pages.json", ROOT / "state/scores.json"
    pages = json.loads(page_file.read_text()) if page_file.exists() else {}
    waiting = store.open_matches(user) if store and changed and ai else []     # before saving, so today's new jobs aren't in it
    shown, removed, more = pipeline(jobs, history, now, cfg, person, http, ai, scores, pages)
    cutoff = (now - timedelta(days=cfg["max_age_days"])).isoformat()
    page_file.write_text(json.dumps({u: p for u, p in pages.items() if p["at"] > cutoff}, ensure_ascii=False))
    # If a source failed, don't count this run as complete, so the next one looks back far enough.
    complete = not any("failed" in w or "HTTP" in w for w in warnings)
    changes, unfinished = resort(waiting, person, ai, cfg["ai"]["batch"], scores) if waiting else ([], "")
    if unfinished:
        more.append(f"Your list isn't fully re-sorted yet, the next run continues. {unfinished}")
    main_file, gone = report.write(folder, now, shown, removed, coverage, warnings + more)
    if not a.preview:
        if store:
            print(f"Sent to the website: {store.save(user, shown, complete, coverage, warnings + more, cfg['history_days'])}")
            if changes:
                print(f"Sorted again: {store.resort(user, changes)}")
        else:
            history.save([j for v in shown.values() for j in v], now, cfg["history_days"], complete=complete)
        history.reject([j for j, why in removed if why.startswith("AI: ") and why != "AI: turned down before"], now, person.text)
        if complete and not unfinished and ai:
            history.remember_profile(person.mark, now)
        if complete and full:
            history.remember_full(now)
    elif waiting:
        print(f"Would sort again: {len(changes)} of {len(waiting)}")
    for s, v in shown.items():
        print(f"\n{s}: {len(v)}")
        for j in v[:15]:
            print(f"  {j.verdict['fit']:>3}  {j.title[:60]} - {j.company[:25]} ({report.age(j, now)}d)")
    for w in warnings + more:
        print("Warning:", w)
    print(f"\nReport:  {main_file}\nRemoved: {gone}")


def search_everyone(store: Store, cfg: dict, http, ai, a, now: datetime) -> int:
    """A separate search for each person on the website. Returns how many failed; one failure never stops the others."""
    people = [p for p in store.people() if not a.user or p[1] == a.user.lower()]
    if not people:
        sys.exit("Nobody to search for: no invited person has a profile yet.")
    failed = 0
    for n, (user, _, person) in enumerate(people, 1):
        print(f"\n=== Person {n} of {len(people)} ({person.role})")
        if not person.ready or person.role not in cfg["search"]:
            print("Skipped: this role has no search yet.")
            continue
        history = RemoteHistory(store, user)
        if a.if_due and (last := history.last_run()) and now - last < timedelta(hours=cfg["min_hours_between"]):
            print(f"Skipped: already searched at {last.astimezone(now.tzinfo):%H:%M}.")
            continue
        if ai:
            ai.left = cfg["ai"]["max_requests"]     # each person gets the full allowance
        try:
            search(person, history, cfg, http, ai, a, now, ROOT / f"reports/person-{n}", store, user)
        except Exception as e:   # noqa: BLE001 - reported, and the run ends as failed
            failed += 1
            print(f"FAILED for person {n}: {type(e).__name__}: {e}"[:400])
    return failed


def main() -> None:
    p = argparse.ArgumentParser(prog="job-radar", description="Find new jobs that fit you.")
    p.add_argument("--no-ai", action="store_true", help="sort by rules only")
    p.add_argument("--preview", action="store_true", help="don't remember the shown jobs as sent")
    p.add_argument("--full", action="store_true", help="read the whole age window again, not just recent days")
    p.add_argument("--site", action="store_true", help="search for everyone on the website, each with their own profile, and send the results there")
    p.add_argument("--profile", type=Path, help="try the profile in this .toml file instead of the one in config.toml; remembers nothing")
    p.add_argument("--if-due", action="store_true", help="with --site: skip people whose last complete search was only a few hours ago")
    p.add_argument("--user", default="", help="with --site: only the person with this email")
    a = p.parse_args()
    cfg = tomllib.loads((ROOT / "config.toml").read_text())
    now = datetime.now().astimezone()
    key, c = "" if a.no_ai else load_key(), cfg["ai"]
    ai = Gemini(key, c["model"], c["requests_per_minute"], c["max_requests"]) if key else None
    http = Http()
    if a.profile:
        a.preview = True
        person = Profile.read(tomllib.loads(a.profile.read_text()))
        search(person, History(":memory:"), cfg, http, ai, a, now, ROOT / "reports" / a.profile.stem)
        return
    if not a.site:
        search(Profile.read(cfg["profile"]), History(ROOT / "state/history.db"), cfg, http, ai, a, now, ROOT / "reports")
        return
    url, secret = load_key("RADAR_DB_URL"), load_key("RADAR_DB_SECRET")
    if not (url and secret):
        sys.exit("Fill in RADAR_DB_URL and RADAR_DB_SECRET in .env first.")
    if failed := search_everyone(Store(url, secret), cfg, http, ai, a, now):
        sys.exit(f"The search failed for {failed} of the people.")


if __name__ == "__main__":
    main()
