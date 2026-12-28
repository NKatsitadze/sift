"""One search per person, and sorting a list again after a profile change. No real database or network."""
from argparse import Namespace
from dataclasses import replace
from datetime import timedelta

import httpx
import pytest
from test_pipeline import ME, FakeAI, answer, quota
from test_rules import NOW, job
from test_store import store

from job_radar import cli
from job_radar.resort import resort

ARGS = {"user": "", "full": False, "preview": False, "if_due": False}
CFG = {"max_age_days": 21, "history_days": 90, "recheck_days": 3, "full_every_days": 7, "min_hours_between": 6, "search": {"developer": {"telegram": [], "sites": []}}, "ai": {"batch": 5, "max_requests": 100}}


def row(n, section="best", caution="", **kw):
    return {"id": f"m{n}", "section": section, "caution": caution, "jobs": {
        "url": f"https://a.com/{n}", "title": f"Dev {n}", "company": f"C{n}", "location": "Worldwide", "salary": "", "sources": ["site:x"],
        "description": "Build React apps. Worldwide.", "posted_on": "2026-12-20", **kw}}


def again(r, person=ME, tmp=None, **kw):
    ai = FakeAI(lambda items: {"jobs": [answer(x["id"], **kw) for x in items]})
    return resort([r], person, ai, 5, tmp / "c.json", log=lambda *_: None)[0][0]


def test_sorting_again(tmp_path):
    def new(section, caution="", tmp=[0], person=ME, **kw):
        tmp[0] += 1
        out = again(row(tmp[0], section, caution), person, tmp_path, **kw)
        return out["section"], out["caution"]
    assert new("best") == ("best", "") and new("check") == ("check", ""), "the place is not judged again"
    assert new("best", reach="only_outside_europe", location_quote="") == ("best", "")
    assert new("best", blocker="US work permit required") == ("best", "US work permit required"), "worth a warning, but the first answer stays"
    assert new("best", blocker="Fluent German required") == ("lower", "Fluent German required")
    assert new("best", level="staff_or_lead") == ("lower", "Staff or Lead")
    assert new("best", role="not_engineering", fit=5) == ("lower", "no longer fits your profile"), "never removed"
    assert new("best", role="backend", fit=45) == ("lower", "backend")
    assert new("lower", "7+ years", person=replace(ME, years=6), years_min=7) == ("best", "")
    assert new("lower", "EU or specific European countries\n7+ years", person=replace(ME, years=6), years_min=7) == ("lower", "EU or specific European countries")
    assert new("lower", "US work permit required") == ("lower", "US work permit required")
    note = "Mentions US working hours: “EST”"
    assert new("best", note) == ("best", note) and new("lower", f"backend\n{note}") == ("best", note)
    assert again(row(99, "lower", "backend", location="Remote", description="React"), ME, tmp_path)["section"] == "check", "the place isn't certain"


def test_a_job_the_ai_could_not_score_stays_as_it_is(tmp_path):
    changes, warning = resort([row(1), row(2)], ME, FakeAI(quota), 5, tmp_path / "c.json", log=lambda *_: None)
    assert changes == [] and "limit" in warning


class Site:
    """The website's database, as far as the search uses it."""
    def __init__(self, people, waiting=()):
        self.list, self.waiting, self.keys, self.runs, self.saved, self.sorted, self.writes = people, list(waiting), {}, {}, {}, [], 0

    def people(self): return self.list
    def open_matches(self, user): return self.waiting

    def rows(self, path):
        user = path.split("user_id=eq.")[1].split("&")[0]
        return [{"key": k, "reach": "yes", "sent_at": NOW.isoformat()} for k in self.keys.get(user, [])] if "sent_keys" in path else self.runs.get(user, [])

    def save(self, user, shown, *_):
        self.writes += 1
        self.saved.setdefault(user, []).append(sorted(j.title for v in shown.values() for j in v))
        self.runs[user] = [{"finished_at": NOW.isoformat()}]

    def resort(self, user, changes):
        self.writes += 1
        self.sorted.append((user, [c["id"] for c in changes]))

    def call(self, method, path, json=None, **_):
        self.writes += 1
        if method == "POST":
            self.keys.setdefault(json[0]["user_id"], set()).update(r["key"] for r in json)


@pytest.fixture
def world(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    (tmp_path / "state").mkdir()
    looks = []

    def collect(http, search, since, role):
        looks.append((NOW - since).days)
        return [job("React Dev"), job("Vue Dev", company="B")], [], []
    monkeypatch.setattr(cli, "collect", collect)
    ai = FakeAI(lambda items: {"jobs": [answer(x["id"]) for x in items]})
    return looks, lambda site, ai=ai, **a: cli.search_everyone(site, CFG, None, ai, Namespace(**{**ARGS, **a}), NOW)


def test_each_person_is_searched_for_separately(world):
    looks, go = world
    site = Site([("u1", "a@x.com", replace(ME, blocked_companies=("B",))), ("u2", "b@x.com", replace(ME, role="designer")), ("u3", "c@x.com", ME)])
    assert go(site) == 0 and site.saved == {"u1": [["React Dev"]], "u3": [["React Dev", "Vue Dev"]]}, "no search for designers yet"
    assert go(site, user="C@x.com") == 0 and [len(v) for v in site.saved.values()] == [1, 2]


def test_one_failure_does_not_stop_the_others(world, capsys):
    _, go = world
    site = Site([("u1", "secret@x.com", ME), ("u2", "b@x.com", ME)])
    save = site.save
    site.save = lambda user, *a: (_ for _ in ()).throw(RuntimeError("database answered 500")) if user == "u1" else save(user, *a)
    assert go(site) == 1 and list(site.saved) == ["u2"]
    out = capsys.readouterr().out
    assert "FAILED for person 1" in out and "secret@" not in out


def test_a_profile_change_means_one_long_look_and_one_sorting(world):
    looks, go = world
    site = Site([("u1", "a@x.com", ME)], [row(1), row(2)])
    go(site)
    go(site)
    assert looks == [22, 3] and site.sorted == [("u1", ["m1", "m2"])], "then daily again"
    site.list = [("u1", "a@x.com", replace(ME, blocked_companies=("Z",)))]
    go(site)
    site.list = [("u1", "a@x.com", replace(ME, min_salary=2000))]
    go(site)
    assert looks == [22, 3, 3, 22] and len(site.sorted) == 2


def test_everything_is_read_again_once_a_week(world):
    """Some sites add jobs with an old date, which the short daily look never sees."""
    looks, go = world
    site = Site([("u1", "a@x.com", ME)])
    rows, age = site.rows, [0]
    site.rows = lambda path: [{**r, "sent_at": (NOW - timedelta(days=age[0])).isoformat()} if r.get("key") == "full:last" else r for r in rows(path)]
    go(site)
    go(site)
    age[0] = 6
    go(site)
    assert looks == [22, 3, 3]
    age[0] = 8
    go(site, preview=True)
    go(site)
    age[0] = 0
    go(site)
    assert looks == [22, 3, 3, 22, 22, 3], "a trial doesn't count as the weekly look"


@pytest.mark.parametrize("hours,if_due,runs", [(5, True, 0), (7, True, 1), (5, False, 1)])
def test_a_backup_start_does_nothing_after_a_finished_search(world, capsys, hours, if_due, runs):
    looks, go = world
    site = Site([("u1", "a@x.com", ME)])
    site.runs["u1"] = [{"finished_at": (NOW - timedelta(hours=hours)).isoformat()}]
    assert go(site, if_due=if_due) == 0 and len(looks) == runs
    assert ("already searched" in capsys.readouterr().out) is (runs == 0)


def test_an_unfinished_sorting_continues_next_time(world):
    looks, go = world
    site = Site([("u1", "a@x.com", ME)], [row(1)])
    go(site, ai=FakeAI(quota))
    assert site.sorted == []
    go(site)
    go(site)
    assert looks == [22, 22, 3] and len(site.sorted) == 1


def test_a_trial_changes_nothing(world):
    _, go = world
    site = Site([("u1", "a@x.com", ME)], [row(1)])
    go(site, preview=True)
    assert site.writes == 0


def test_only_invited_people_with_a_profile():
    users = [{"id": "u1", "email": "A@x.com", "email_confirmed_at": "t"}, {"id": "u2", "email": "removed@x.com", "email_confirmed_at": "t"},
             {"id": "u3", "email": "new@x.com", "email_confirmed_at": "t"}, {"id": "u4", "email": "a2@x.com", "email_confirmed_at": None}]
    profile = {"role": "developer", "level": "senior", "years": 4, "skills": ["React"], "blocked_companies": ["Z"], "updated_at": "t"}

    def handler(r):
        path = r.url.path
        if "users" in path:
            return httpx.Response(200, json={"users": users if r.url.params["page"] == "1" else []})
        return httpx.Response(200, json=[{"email": e} for e in ("a@x.com", "new@x.com", "a2@x.com")] if "allowed" in path
                              else [{**profile, "user_id": u} for u in ("u1", "u2", "u4")])
    people = store(handler).people()
    assert [(u, e) for u, e, _ in people] == [("u1", "a@x.com")] and people[0][2].blocked_companies == ("Z",)
    with pytest.raises(RuntimeError, match="500"):
        store(lambda r: httpx.Response(500, json={"message": "down"})).people()
