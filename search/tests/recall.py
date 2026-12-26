"""Missed-job test: uv run python tests/recall.py

The private version runs this on 144 real posts, labelled before the rules were written, with half of them kept aside. Real posts belong to
the people who wrote them, so this copy has invented ones: fewer and simpler, but the same checks.
"""
from datetime import datetime, timedelta, timezone

from job_radar.models import Job
from job_radar.normalize import split_post
from job_radar.rules import remove_reason

END = datetime(2026, 12, 25, 9, tzinfo=timezone.utc)
ROLES = ["Senior Frontend Engineer", "Full Stack Developer", "React Developer", "AI Engineer", "Product Engineer", "Next.js Developer", "LLM Engineer"]
FIRST, LAST = ["Zeph", "Tinder", "Ravel", "Mirra", "Juni", "Pebbl", "Mizzen", "Parv", "Orlin", "Rux"], ["anta", "fold", "beam", "vane", "loft", "orin", "bay"]


def _post(channel: str, number: int, days: float, text: str, links: list[list]) -> list[Job]:
    return split_post(channel, {"id": number, "url": f"https://t.me/{channel}/{number}", "date": (END - timedelta(days=days)).isoformat(),
                                "text": text, "links": links})


def telegram_jobs() -> list[Job]:
    """30 days of posts from two invented channels: single jobs, daily digests, and re-posts of jobs already seen."""
    jobs: list[Job] = []
    for n in range(420):
        company, role = FIRST[n % 10] + LAST[n // 10 % 7] + ("" if n < 70 else f" {n // 70}"), ROLES[n % 7]
        address = f"https://jobs.ashbyhq.com/{company.lower().replace(' ', '-')}/{n}"
        text = f"{role} at {company}\n\nRemote, worldwide\n\n{company} is hiring. You will work with React, TypeScript and Python. Job {n}.\n\nApply here"
        jobs += _post("demo_jobs", n, 30 - n / 14, text, [["Apply here", address, 6]])
        if n % 9 == 0:                                                        # the same job again, a few days later, in other words
            jobs += _post("demo_remote", n, max(0, 25 - n / 14), f"{role} at {company}\n\nStill open! Remote, worldwide.\n\nApply", [["Apply", address, 4]])
        if n % 60 == 0:
            rows = [f"{ROLES[(n + i) % 7]} at Digest{n + i}" for i in range(5)]
            links = [[row, f"https://jobs.lever.co/digest{n + i}/{i}", 2 + i * 3] for i, row in enumerate(rows)]
            jobs += _post("demo_digest", n, 30 - n / 14, "Remote jobs today\n\n" + "\n".join(f"{row}\nWorldwide\n" for row in rows), links)
    return jobs


def why(job: Job) -> str:
    """The rules' answer on the day the job was posted."""
    return remove_reason(job, job.posted + timedelta(hours=12))


# (label, split, title, location, text)
_LABELLED = [
    ("good", "tune", "Senior Full Stack Engineer", "Worldwide", "React, TypeScript and Node.js. Work from anywhere."),
    ("good", "tune", "AI Product Engineer", "Remote (EMEA)", "Build LLM features in TypeScript and Python. Remote within EMEA time zones."),
    ("good", "test", "Frontend Developer (React)", "Georgia, Armenia, Serbia", "React and Next.js. Remote in the listed countries."),
    ("good", "test", "Software Engineer, Web & Marketing", "Remote", "Next.js and TypeScript. A fully remote team."),
    ("ok", "tune", "Fullstack-разработчик", "Удалённо", "React и Node.js. Полная удалёнка."),
    ("ok", "test", "Staff Frontend Engineer", "Worldwide", "React. 9+ years of experience. Remote."),
    ("no", "tune", "Senior Accountant", "Worldwide", "Monthly reports and taxes. Remote."),
    ("no", "tune", "Frontend Engineer", "New York, on-site", "React. This is an on-site role in our New York office, five days a week."),
    ("no", "test", "Sales Manager", "Remote", "Find new customers. Remote."),
    ("no", "test", "Embedded C++ Engineer", "Worldwide", "Firmware for sensors in C++. Remote."),
]


def example(label: str, split: str, title: str, location: str, text: str) -> dict:
    job = Job(source="site:board_a", url=f"https://jobs.example/{abs(hash(title))}", title=title, company="Zephanta", location=location, text=text, posted=END)
    return {"n": title, "label": label, "split": split, "job": job.to_dict()}


def labelled() -> list[dict]:
    return [example(*row) for row in _LABELLED]


def must_find() -> dict[str, list[Job]]:
    return {x["n"]: [Job.from_dict(x["job"])] for x in labelled() if x["label"] == "good"}


if __name__ == "__main__":
    for split in ("tune", "test"):
        for label in ("good", "ok", "no"):
            rows = [(x["n"], why(Job.from_dict(x["job"]))) for x in labelled() if x["split"] == split and x["label"] == label]
            print(f"{split}/{label}: {len(rows)} jobs, {sum(bool(reason) for _, reason in rows)} removed", *[f"\n   {r}" for r in rows if r[1]])
