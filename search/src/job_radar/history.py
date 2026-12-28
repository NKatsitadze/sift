"""Remembers every job already shown, so none is ever sent twice."""
from __future__ import annotations

import hashlib
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from .models import Job
from .normalize import keys


def reject_keys(job: Job, profile: str) -> list[str]:
    """Identities of a job the AI turned down. They depend on the profile, so a changed profile gets a fresh look at everything.

    The exact link counts when there is one: another post with the same title may be a different job."""
    ks = keys(job)
    mark = hashlib.sha256(profile.encode()).hexdigest()[:10]
    return [f"no:{mark}:{k}" for k in sorted({k for k in ks if k.startswith("link:")} or ks)]


class History:
    def __init__(self, path: Path | str):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.executescript("""
            create table if not exists sent (key text primary key, at text not null, title text, url text, reach text);
            create table if not exists runs (at text not null);""")

    def seen(self, job: Job) -> str:
        """'' if never sent, 'europe' if only a version closed to Georgia was sent, otherwise 'yes'."""
        ks = list(keys(job))
        marks = ",".join("?" * len(ks))
        reach = {r[0] for r in self.db.execute(f"select reach from sent where key in ({marks})", ks)}
        return "" if not reach else "europe" if reach == {"europe"} else "yes"

    def was_sent(self, job: Job, reach: str) -> bool:
        """The same job is never sent twice, with one exception: a Europe-only version was sent and this one may be open to Georgia."""
        before = self.seen(job)
        return before == "yes" or (before == "europe" and reach in ("europe", "outside"))

    def was_rejected(self, job: Job, profile: str) -> bool:
        """Asked twice, the AI can change its mind about a borderline job. The first answer stands."""
        ks = reject_keys(job, profile)
        return self.db.execute(f"select 1 from sent where key in ({','.join('?' * len(ks))})", ks).fetchone() is not None

    def reject(self, rejected: list[Job], now: datetime, profile: str) -> None:
        with self.db:
            self.db.executemany("insert or ignore into sent values (?,?,?,?,?)",
                                [(k, now.isoformat(), j.title, j.url, "yes") for j in rejected for k in reject_keys(j, profile)])

    def searched(self, mark: str) -> bool:
        """True when the last complete run already used this exact profile."""
        return self.db.execute("select 1 from sent where key = ?", (f"profile:{mark}",)).fetchone() is not None

    def remember_profile(self, mark: str, now: datetime) -> None:
        """Only the latest profile counts, so going back to an older one is a change too."""
        with self.db:
            self.db.execute("delete from sent where key like 'profile:%'")
            self.db.execute("insert into sent (key, at, reach) values (?,?,'yes')", (f"profile:{mark}", now.isoformat()))

    def full_due(self, now: datetime, days: int) -> bool:
        """True when the last complete look at the whole age window is `days` old, or never happened."""
        row = self.db.execute("select at from sent where key = 'full:last'").fetchone()
        return not row or now - datetime.fromisoformat(row[0]) > timedelta(days=days)

    def remember_full(self, now: datetime) -> None:
        with self.db:
            self.db.execute("insert or replace into sent (key, at, reach) values ('full:last',?,'yes')", (now.isoformat(),))

    def last_run(self) -> datetime | None:
        row = self.db.execute("select max(at) from runs").fetchone()
        return datetime.fromisoformat(row[0]) if row and row[0] else None

    def save(self, jobs: list[Job], now: datetime, keep_days: int, complete: bool = True) -> None:
        """Call only after the report is safely written. All or nothing."""
        with self.db:
            for j in jobs:
                self.db.executemany("insert or replace into sent values (?,?,?,?,?)",
                                    [(k, now.isoformat(), j.title, j.url, "europe" if j.verdict["georgia"] == "europe" else "yes") for k in keys(j)])
            if complete:
                self.db.execute("insert into runs values (?)", (now.isoformat(),))
            self.db.execute("delete from sent where at < ?", ((now - timedelta(days=keep_days)).isoformat(),))
