"""What one person is looking for. Every rule that depends on the person is here."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass

from . import pay
from .models import Job
from .roles import ROLES

EXTRA_YEARS = 2   # jobs often ask for a little more than they need
UNFIT_LEVELS = {"junior": {"senior", "staff_or_lead"}, "middle": {"staff_or_lead"}, "senior": {"junior", "staff_or_lead"}, "lead": {"junior"}}
LEVEL_REASON = {"junior": "junior level", "senior": "senior level", "staff_or_lead": "Staff or Lead"}
ALSO_FITS = {"junior": "junior jobs and internships", "middle": "middle and senior jobs, equally", "senior": "senior and middle jobs, equally",
             "lead": "lead, staff and senior jobs, equally"}

CITIES = {"tbilisi": r"t['’]?bilisi|тбилиси|თბილის", "batumi": r"batumi|батуми|ბათუმ", "kutaisi": r"kutaisi|кутаиси|ქუთაის"}
CONTACT = re.compile(r"\S+@\S+\.\w+|https?://\S+|\bwww\.\S+|\b(?:t\.me|linkedin\.com|github\.com)/\S+|(?<!\S)@\w{4,}|\+\d[\d\s().-]{7,}\d|\b\d{9,}\b|\b5\d\d(?:[ -]?\d\d){3}\b", re.I)


def without_contacts(text: str) -> str:
    """People type contacts into free text. Gemini never needs them."""
    return " ".join(CONTACT.sub(" ", text).split())


def _cyrillic(title: str) -> bool:
    """True when most letters are Cyrillic. Telegram cards translate the text but keep the employer's own title."""
    letters = [c for c in title if c.isalpha()]
    return sum("\u0400" <= c <= "\u04ff" for c in letters) * 2 > len(letters)


@dataclass(frozen=True)
class Profile:
    role: str
    level: str
    years: int
    skills: tuple[str, ...] = ()
    languages: tuple[str, ...] = ("English",)
    work_modes: tuple[str, ...] = ("remote",)
    city: str = ""
    min_salary: int | None = None      # per month
    salary_currency: str = "EUR"
    blocked_companies: tuple[str, ...] = ()
    wishes: str = ""

    @classmethod
    def read(cls, row: dict) -> "Profile":
        """From the website's database or config.toml. Anything else in the row is ignored."""
        return cls(**{k: tuple(v) if isinstance(v, list) else v for k, v in row.items() if k in cls.__dataclass_fields__})

    @property
    def ready(self) -> bool:
        return self.role in ROLES

    @property
    def text(self) -> str:
        """The candidate as Gemini sees them: no name, contacts, blocked companies or salary."""
        away = [m for m in ("hybrid", "office") if m in self.work_modes]
        place = " or ".join([*(["remote"] if "remote" in self.work_modes else []), *([f"{' or '.join(away)} in {self.city}"] if away else [])])
        lines = [
            ROLES[self.role].wants,
            f"Level: {self.level}, about {self.years} years of experience. Suitable: {ALSO_FITS[self.level]}.",
            f"Main skills: {', '.join(filter(None, map(without_contacts, self.skills)))}.",
            f"Work: {place} only.",
            f"Languages: {', '.join(self.languages)}. No other languages.",
            "Lives in the country of Georgia (UTC+4). Not an EU citizen and has no EU, UK or US work permit.",
        ]
        if wishes := without_contacts(self.wishes):
            lines.append(f"In their own words: {wishes}")
        return "\n".join(lines)

    @property
    def mark(self) -> str:
        """Changes when any answer changes. Blocking a company is not a new search."""
        answers = {k: v for k, v in asdict(self).items() if k != "blocked_companies"}
        return hashlib.sha256(json.dumps(answers, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]

    def is_local(self, job: Job) -> bool:
        """The post names this person's city."""
        name = self.city.strip().lower()
        pattern = CITIES.get(name) or (rf"(?<!\w){re.escape(name)}(?!\w)" if name else "")
        return bool(pattern) and re.search(pattern, f"{job.title}\n{job.location}\n{job.text}\n{job.page_text}", re.I) is not None

    def takes(self, job: Job, mode: str = "") -> bool:
        """True when an office or hybrid job suits this person. Without a mode, either kind they chose will do."""
        chosen = {"hybrid", "office"} & set(self.work_modes)
        return (mode in chosen if mode else bool(chosen)) and self.is_local(job)

    def judge(self, job: Job) -> None:
        """Adds what this person's own limits say about a scored job."""
        v, against = job.verdict, []
        if v["years_min"] > self.years + EXTRA_YEARS:
            against.append(f"{v['years_min']}+ years")
        if v["level"] in UNFIT_LEVELS[self.level]:
            against.append(LEVEL_REASON[v["level"]])
        if "Russian" not in self.languages and _cyrillic(job.title):
            against.append("written in Russian, so it probably requires the language")
        if self.min_salary and pay.below(v.get("salary") or job.salary, self.min_salary, self.salary_currency):
            against.append("pays less than your minimum")
        v["against"] = against
        v["local"] = v["work_mode"] in ("hybrid", "office") and self.takes(job, v["work_mode"])
        if v["local"]:
            v["georgia"] = "yes"      # an office in this person's own city
