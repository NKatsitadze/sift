"""Saves results to the private website's database (Supabase), one person at a time."""
from __future__ import annotations

import re
from datetime import datetime
from urllib.parse import urlsplit

import httpx

from . import report
from .history import History, reject_keys
from .models import Job
from .profile import Profile
from .normalize import SKIP_HOST, keys, link_key, norm_company, norm_title

SECTIONS = {report.BEST: "best", report.CHECK: "check", report.LOWER: "lower"}


class Store:
    """Talks to the database with the secret key. That key must never reach the website."""

    def __init__(self, url: str, secret: str, client: httpx.Client | None = None):
        self.base = url.rstrip("/")
        self.client = client or httpx.Client(timeout=60)
        self.headers = {"apikey": secret}
        if not secret.startswith("sb_"):          # older projects use a long token, which goes in both headers
            self.headers["Authorization"] = f"Bearer {secret}"

    def call(self, method: str, path: str, **kw):
        r = self.client.request(method, self.base + path, headers={**self.headers, **kw.pop("headers", {})}, **kw)
        if r.status_code >= 400:
            what = r.json().get("message", "") if "json" in r.headers.get("content-type", "") else ""
            raise RuntimeError(f"database answered {r.status_code}: {str(what)[:200]}")
        return r.json() if r.content else None

    def rows(self, path: str) -> list[dict]:
        """Every row, 1,000 at a time: the API never returns more in one answer."""
        out: list[dict] = []
        while True:
            part = self.call("GET", f"{path}&limit=1000&offset={len(out)}")
            out += part
            if len(part) < 1000:
                return out

    def people(self) -> list[tuple[str, str, Profile]]:
        """(id, email, profile) of everyone who is still invited and has filled in a profile."""
        invited = {r["email"] for r in self.rows("/rest/v1/allowed_emails?select=email&order=email")}
        emails: dict[str, str] = {}
        page = 1
        while users := self.call("GET", f"/auth/v1/admin/users?page={page}&per_page=200")["users"]:
            emails |= {u["id"]: (u.get("email") or "").lower() for u in users if u.get("email_confirmed_at")}
            page += 1
        return [(r["user_id"], emails[r["user_id"]], Profile.read(r))
                for r in self.rows("/rest/v1/profiles?select=*&order=user_id") if emails.get(r["user_id"]) in invited]

    def open_matches(self, user: str) -> list[dict]:
        """Jobs still waiting for a decision that can be scored again: the AI was allowed to read them and their text is kept."""
        return self.rows("/rest/v1/matches?select=id,section,caution,jobs!inner(url,title,company,location,salary,sources,description,posted_on)"
                         f"&user_id=eq.{user}&status=eq.new&scored=is.true&jobs.description=neq.&order=id")

    def resort(self, user: str, changes: list[dict]) -> int:
        return self.call("POST", "/rest/v1/rpc/resort_matches", json={"p_user": user, "p_items": changes})

    def save(self, user: str, shown: dict[str, list[Job]], complete: bool, coverage: list[str], warnings: list[str], keep_days: int) -> int:
        """One transaction: either everything is saved, or nothing is and the next run sends it."""
        items = [item(j, section) for section, jobs in shown.items() for j in jobs]
        return self.call("POST", "/rest/v1/rpc/save_run", json={
            "p_user": user, "p_items": items, "p_complete": complete, "p_coverage": coverage, "p_warnings": warnings, "p_keep_days": keep_days})


class RemoteHistory(History):
    """The same "never send twice" rules as History, with one person's keys loaded from the database."""

    def __init__(self, store: Store, user: str):
        super().__init__(":memory:")
        self.store, self.user = store, user
        with self.db:
            self.db.executemany("insert into sent (key, at, reach) values (?,?,?)",
                                [(r["key"], r["sent_at"], r["reach"]) for r in store.rows(f"/rest/v1/sent_keys?select=key,reach,sent_at&user_id=eq.{user}&order=key")])
            self.db.executemany("insert into runs values (?)",
                                [(r["finished_at"],) for r in store.rows(f"/rest/v1/runs?select=finished_at&complete=is.true&user_id=eq.{user}&order=id")])

    def reject(self, rejected: list[Job], now: datetime, profile: str) -> None:
        rows = [{"user_id": self.user, "key": k, "reach": "yes", "sent_at": now.isoformat()} for k in sorted({k for j in rejected for k in reject_keys(j, profile)})]
        for i in range(0, len(rows), 500):
            self.store.call("POST", "/rest/v1/sent_keys?on_conflict=user_id,key", json=rows[i:i + 500], headers={"Prefer": "resolution=ignore-duplicates,return=minimal"})

    def remember_profile(self, mark: str, now: datetime) -> None:
        self.store.call("POST", "/rest/v1/sent_keys?on_conflict=user_id,key", json=[{"user_id": self.user, "key": f"profile:{mark}", "reach": "yes", "sent_at": now.isoformat()}],
                        headers={"Prefer": "resolution=merge-duplicates,return=minimal"})
        self.store.call("DELETE", f"/rest/v1/sent_keys?user_id=eq.{self.user}&key=like.profile:*&key=neq.profile:{mark}")

    def remember_full(self, now: datetime) -> None:
        self.store.call("POST", "/rest/v1/sent_keys?on_conflict=user_id,key", json=[{"user_id": self.user, "key": "full:last", "reach": "yes", "sent_at": now.isoformat()}],
                        headers={"Prefer": "resolution=merge-duplicates,return=minimal"})

    def save(self, *_, **__) -> None:
        raise NotImplementedError("Store.save records the jobs and the sent keys together")


def item(job: Job, section: str) -> dict:
    """One job as the database expects it."""
    v = job.verdict
    reach = "europe" if v["georgia"] == "europe" else "yes"
    return {
        "reach": reach,
        "keys": sorted(keys(job)),
        "job": {
            "link_key": _identity(job), "url": job.url, "title": job.title[:300], "company": job.company[:200],
            "location": " ".join((", ".join(job.countries) or job.location).split())[:3000], "salary": (v.get("salary") or job.salary)[:120],
            "posted_on": _day(job.earliest), "date_is_original": job.original is not None,
            "sources": job.sources or [job.source], "page_state": job.page_state,
            "description": description(job),
        },
        "match": {
            "section": SECTIONS[section], "fit": v["fit"], "scored": v["scored"], "role": v["role"], "frontend_share": v["frontend_share"],
            "years_min": min(v["years_min"], 50), "reason": v["reason"][:400], "resent": "resent" in job.notes,
            "caution": "\n".join(report.warnings(job, section))[:400],
        },
    }


def description(job: Job) -> str:
    """The post as plain text, so a job can be judged on the website without opening every link."""
    text = job.text if len(job.text) >= 500 or not job.page_text else f"{job.text}\n\n{job.page_text}"
    return re.sub(r"\n{3,}", "\n\n", text.replace("\x00", "")).strip()[:8000]


def _identity(job: Job) -> str:
    """One link can announce several roles (a shared post), so there the title belongs to the identity."""
    link = link_key(job.url)
    if link and "shared-link" not in job.notes and not SKIP_HOST.search(urlsplit(job.url).netloc):
        return link
    return f"{link or urlsplit(job.url).netloc}|{norm_company(job.company)}|{norm_title(job.title)}"


def _day(when: datetime) -> str:
    return when.astimezone().date().isoformat()
