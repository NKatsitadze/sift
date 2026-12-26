"""The one record type that flows through the whole pipeline."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime


# Notes about who said where a job is open.
OWN = "own-page"          # the employer
UNPROVEN = "unproven"     # only We Work Remotely, whose "Anywhere in the World" is usually wrong


@dataclass
class Job:
    source: str                      # e.g. "telegram:jobs404" or "site:himalayas"
    url: str                         # best link to apply
    title: str
    text: str
    posted: datetime                 # when the source published it
    company: str = ""
    location: str = ""               # location text exactly as the source gave it
    original: datetime | None = None # earliest date stated for the job itself
    post_url: str = ""               # the Telegram post or listing it came from
    links: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    salary: str = ""
    ai_ok: bool = True               # False: the site forbids AI training, so never send it to Gemini
    is_article: bool = False         # a post that isn't a job (résumé, ad, news)
    notes: list[str] = field(default_factory=list)
    aliases: list[str] = field(default_factory=list)  # identities of the copies merged into this job
    # filled in by enrich
    countries: list[str] = field(default_factory=list)  # full country list from structured data
    page_state: str = "unchecked"    # open | closed | blocked | unchecked
    page_text: str = ""              # only kept when the page's site allows AI use
    # filled in by score
    verdict: dict = field(default_factory=dict)

    @property
    def earliest(self) -> datetime:
        return min(self.posted, self.original) if self.original else self.posted

    def to_dict(self) -> dict:
        d = asdict(self)
        d["posted"] = self.posted.isoformat()
        d["original"] = self.original.isoformat() if self.original else None
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Job":
        d = dict(d)
        d["posted"] = datetime.fromisoformat(d["posted"])
        d["original"] = datetime.fromisoformat(d["original"]) if d.get("original") else None
        return cls(**d)
