"""Asks Gemini to judge each job, then checks its answers in code. A failure never drops a job."""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path

import httpx

from . import geo
from .models import Job
from .roles import ROLES, Role

URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
DEVELOPER = ROLES["developer"]
REACH = ["georgia_named", "worldwide", "emea_or_european_time_zone", "europe_without_detail", "eu_or_named_european_countries", "only_outside_europe", "unclear"]
_FIELDS = {
    "id": {"type": "string"},
    "role": {"type": "string", "enum": []},       # each role has its own answers
    "frontend_share": {"type": "integer", "description": "0-100, estimated share of frontend work"},
    "work_mode": {"type": "string", "enum": ["remote", "hybrid", "office", "unclear"], "description": "hybrid: some days in an office"},
    "reach": {"type": "string", "enum": REACH, "description": "Who may apply, by location"},
    "location_quote": {"type": "string", "description": "Exact words copied from the job that support reach, or empty"},
    "years_min": {"type": "integer", "description": "Minimum years of experience required, -1 if not stated"},
    "level": {"type": "string", "enum": ["junior", "middle", "senior", "staff_or_lead", "unclear"]},
    "salary": {"type": "string", "description": "As stated, or empty"},
    "blocker": {"type": "string", "description": "A hard requirement the candidate cannot meet (work permit, native language, clearance), or empty"},
    "fit": {"type": "integer", "description": "0-100 match of the work, skills and level with the candidate, as if they could be hired anywhere"},
    "reason": {"type": "string", "description": "Under 20 words, in English"},
}


def schema(role: Role) -> dict:
    """The form Gemini has to fill in for each job."""
    fields = {k: v for k, v in _FIELDS.items() if k != "frontend_share" or role.frontend_share}
    fields["role"] = {"type": "string", "enum": list(role.kinds)}
    return {"type": "object", "required": ["jobs"],
            "properties": {"jobs": {"type": "array", "items": {"type": "object", "required": list(fields), "properties": fields}}}}


_R, _H = r"(?:remote|удал[её]нн?\w*|віддален\w*)(?: (?:work|работа|робота))?", r"(?:hybrid|гибрид\w*|гібрид\w*|office|офис\w*)"
REMOTE_OPTION = re.compile(rf"\b{_R}\s*(?:/|or|или|або)\s*{_H}|\b{_H}\s*(?:/|or|или|або)\s*{_R}", re.I)


class QuotaError(Exception):
    pass


def output_text(data) -> str:
    """Finds the model's final text in the API response, whatever the wrapper looks like."""
    if isinstance(data.get("output_text"), str):
        return data["output_text"]
    texts = []

    def walk(x):
        if isinstance(x, list):
            for y in x:
                walk(y)
        elif isinstance(x, dict):
            if x.get("type") == "text" and isinstance(x.get("text"), str):
                texts.append(x["text"])
            elif "thought" not in str(x.get("type")) and x.get("type") != "user_input":
                for k, y in x.items():
                    if k not in ("input", "response_format", "system_instruction"):
                        walk(y)

    walk(data)
    for start in range(len(texts)):          # joined tail first, then shorter tails
        joined = "".join(texts[start:])
        try:
            json.loads(joined)
            return joined
        except ValueError:
            continue
    return "".join(texts)


class Gemini:
    def __init__(self, key: str, model: str, per_minute: int, max_requests: int):
        self.key, self.model, self.gap, self.left = key, model, 60 / per_minute, max_requests
        self.client = httpx.Client(timeout=120)
        self.last = 0.0
        self.used = 0

    def ask(self, system: str, user: str, form: dict) -> dict:
        for attempt in range(3):
            if self.left <= 0:
                raise QuotaError("request limit in config.toml reached")
            time.sleep(max(0, self.last + self.gap - time.monotonic()))
            self.last, self.left, self.used = time.monotonic(), self.left - 1, self.used + 1
            try:
                r = self.client.post(URL, headers={"x-goog-api-key": self.key, "Api-Revision": "2026-05-20"}, json={
                    "model": self.model, "store": False, "system_instruction": system, "input": user,
                    "response_format": {"type": "text", "mime_type": "application/json", "schema": form}})
            except httpx.HTTPError:
                continue
            if r.status_code == 200:
                return json.loads(output_text(r.json()))
            if r.status_code == 429:
                if attempt == 2 or re.search(r"per ?day|daily", r.text, re.I):
                    raise QuotaError("Gemini's free limit was reached")
                time.sleep(20 * (attempt + 1))
            elif r.status_code < 500:
                # The body can echo request details; keep only Google's message.
                message = (r.json().get("error") or {}).get("message", "") if "json" in r.headers.get("content-type", "") else ""
                raise RuntimeError(f"Gemini refused the request ({r.status_code}): {message[:300]}")
            else:
                time.sleep(5 * (attempt + 1))
        raise RuntimeError("Gemini did not answer")


def payload(job: Job) -> dict:
    text = job.text if len(job.text) >= 500 else f"{job.text}\n{job.page_text}"
    if len(text) > 4000:
        text = text[:3000] + "\n...\n" + text[-1000:]
    countries = ", ".join(job.countries[:60])
    return {"title": job.title, "company": job.company, "location": job.location[:600],
            **({"open_to_countries": countries} if countries else {}), "text": text}


def fingerprint(job: Job, model: str, profile: str, role: Role = DEVELOPER) -> str:
    return hashlib.sha256(json.dumps([role.version, model, profile, payload(job)], ensure_ascii=False).encode()).hexdigest()


def score(jobs: list[Job], ai, profile: str, batch: int, cache_file: Path, log=print, role: Role = DEVELOPER) -> str:
    """Fills job.verdict. Returns a warning, empty when every job that may be sent was scored."""
    cache = json.loads(cache_file.read_text()) if cache_file.exists() else {}
    todo, warning = [], ""
    model, form = ai.model if ai else "", schema(role)
    for j in jobs:
        hit = cache.get(fingerprint(j, model, profile, role)) if j.ai_ok and ai else None
        if hit:
            j.verdict = check(j, hit)
        elif j.ai_ok and ai:
            todo.append(j)
        else:
            j.verdict = by_rules(j, role)
    if not ai:
        return "No Gemini key: jobs were sorted by rules only."

    def run(group: list[Job]) -> list[Job]:
        """Scores a group; returns the jobs the model skipped or answered badly."""
        items = [{"id": f"j{i}", **payload(j)} for i, j in enumerate(group)]
        found = ai.ask(role.rules + profile, json.dumps(items, ensure_ascii=False), form).get("jobs", [])
        answers = {str(a.get("id")): a for a in found if isinstance(a, dict)}
        missed = []
        for i, j in enumerate(group):
            a = answers.get(f"j{i}")
            if a and valid(a, role):
                cache[fingerprint(j, model, profile, role)] = a
                j.verdict = check(j, a)
            else:
                missed.append(j)
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(cache, ensure_ascii=False))
        return missed

    queue = [todo[i:i + batch] for i in range(0, len(todo), batch)]
    failures = 0
    while queue:
        group = queue.pop(0)
        try:
            missed = run(group)
            failures = 0
            if len(group) > 1:
                queue += [[j] for j in missed]
        except QuotaError as e:
            warning = str(e)
            break
        except (RuntimeError, ValueError, AttributeError) as e:
            failures += 1
            warning = str(e)[:300]
            if "refused" in warning or failures >= 3:
                break
            if len(group) > 1:                       # one bad post shouldn't cost the whole batch
                half = len(group) // 2
                queue += [group[:half], group[half:]]
        log(f"  scored {sum(1 for j in todo if j.verdict)}/{len(todo)}")
    left = [j for j in todo if not j.verdict]
    for j in left:
        j.verdict = by_rules(j, role)
    return f"{len(left)} jobs not scored by AI: {warning or 'no valid answer'}" if left else ""


def valid(a: dict, role: Role = DEVELOPER) -> bool:
    return (a.get("role") in role.kinds and a.get("reach") in REACH and isinstance(a.get("fit"), int)
            and isinstance(a.get("years_min"), int) and (isinstance(a.get("frontend_share"), int) or not role.frontend_share))


def _squash(s: str) -> str:
    return " ".join(re.findall(r"[\w+]+", s.lower()))


OFFICE = re.compile(r"office|hybrid|on-?site|in[- ]person|relocat|days? (?:a|per) week|офис|гибрид|релокац|на месте|переезд|ოფის|ჰიბრიდ", re.I)
GUESSED = re.compile(r"\bimplicit|\bimplied|post(?:'s)? language|language of the post|\bcontext$", re.I)


def check(job: Job, a: dict) -> dict:
    """Combines the model's answer with what code can verify about location."""
    v = {"frontend_share": -1, **a, "answer": a, "scored": True, "fit": max(0, min(100, a["fit"]))}
    p = payload(job)
    if v.get("work_mode") in ("hybrid", "office") and REMOTE_OPTION.search(f"{p['title']}\n{p['location']}\n{p['text']}"):
        v["work_mode"] = "unclear"                   # remote is offered as a choice, so it must not be removed
    elif v.get("work_mode") in ("hybrid", "office") and not (OFFICE.search(f"{p['title']}\n{p['location']}\n{p['text']}") or job.location):
        v["work_mode"] = "unclear"                   # the post says nothing about an office: "flexible hours" is not "hybrid"
    if GUESSED.search(v.get("blocker") or ""):
        v["blocker"] = ""                            # "required implicitly by post language": nobody asked for it
    quote = _squash(a.get("location_quote") or "")
    seen = _squash(" ".join([p["title"], p["location"], p.get("open_to_countries", ""), p["text"]]))
    reach = a["reach"]
    if reach != "unclear" and (not quote or quote not in seen):
        reach = "unclear"
        v["quote_failed"] = True
    v["georgia"] = {"georgia_named": "yes", "worldwide": "yes", "emea_or_european_time_zone": "yes",
                    "eu_or_named_european_countries": "europe", "only_outside_europe": "outside"}.get(reach, "unclear")
    if v["georgia"] == "yes" and geo.classify(a["location_quote"]) != "yes":
        v["georgia"] = "unclear"                     # "Remote" or "Remote - US" is a real quote, but proves nothing
    listed = geo.classify_job(job.location, job.countries)
    if job.countries and listed == "yes" and quote and quote in seen and geo.classify(a["location_quote"]) == "outside":
        v["georgia"] = "unclear"                     # listed as "anywhere", but the post says "Remote - United States"
    elif job.countries:
        v["georgia"] = listed                        # a structured list beats the model's reading, also when it contradicts the text
    elif v["georgia"] == "unclear":
        v["georgia"] = listed
    elif (v["georgia"], listed) in {("outside", "yes"), ("outside", "europe"), ("yes", "europe")}:
        v["georgia"] = "unclear"                     # disagreement: show it instead of removing it
    return by_listing(job, v)


def by_listing(job: Job, v: dict) -> dict:
    """A LinkedIn job listed for another country is usually only for people there. That lowers it, but never removes it."""
    country = geo.listed_for(job.url)
    if country and country != "Georgia" and not job.countries:
        if v["georgia"] == "yes":
            v["georgia"] = "unclear"                 # the post says it is open, the listing says otherwise
        elif v["georgia"] == "unclear":
            v["georgia"], v["listed_for"] = "europe", country
    return v


def recheck(job: Job) -> None:
    """Judges the location again after a job page added facts."""
    if job.verdict["scored"]:
        job.verdict = check(job, job.verdict["answer"])
    else:
        job.verdict["georgia"] = geo.classify_job(job.location, job.countries)
        by_listing(job, job.verdict)


def by_rules(job: Job, role: Role = DEVELOPER) -> dict:
    """A rough verdict for jobs the AI may not or could not read."""
    core = role.core.search(job.title)
    years = [int(x) for x in re.findall(r"(\d{1,2})\s*\+?\s*(?:years|yrs|лет|года?)\b", job.text[:6000], re.I) if int(x) < 16]
    return by_listing(job, {"scored": False, "role": "unknown", "georgia": geo.classify_job(job.location, job.countries),
            "work_mode": "unclear", "years_min": min(years) if years else -1, "level": "unclear", "salary": "",
            "blocker": "", "fit": 60 if core else 40, "frontend_share": -1, "reason": "", "location_quote": ""})
