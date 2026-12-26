"""The designer search: titles, who is believed about a location, company feeds, and two roles in one run."""
import json
from argparse import Namespace
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from design_recall import DESIGNER, design_labels, design_why
from test_people import ARGS, CFG, Site
from test_pipeline import ME, FakeAI, answer
from test_rules import NOW, job

from job_radar import cli, report
from job_radar.geo import classify
from job_radar.http import Http
from job_radar.models import OWN, UNPROVEN, Job
from job_radar.normalize import merge, split_post
from job_radar.roles import ROLES
from job_radar.rules import remove_reason
from job_radar.score import check, schema, valid
from job_radar.sources import companies
from job_radar.sources.sites import awork, epam

DESIGN = ROLES["designer"]


def test_no_good_labelled_design_job_is_removed():
    lost = [(x["n"], x["job"]["title"], design_why(Job.from_dict(x["job"]))) for x in design_labels() if x["label"] != "no"]
    assert [r for r in lost if r[2] and not r[2].startswith("older")] == []


@pytest.mark.parametrize("title,fits", [
    ("Senior Product Designer", True), ("UX Engineer", True), ("Design Lead", True), ("Figma Specialist", True), ("Senior Designer", True),
    ("Продуктовый дизайнер", True), ("Дизайнер интерфейсов", True), ("UI/UX დიზაინერი", True), ("ვებ დიზაინერი", True), ("დიზაინერი", True),
    ("Graphic Designer (Landing Pages & Web)", True), ("Frontend Designer", True),
    ("Graphic Designer", False), ("Motion Designer", False), ("Графический дизайнер", False), ("გრაფიკული დიზაინერი", False),
    ("Product Design Engineer", False), ("Mechanical Design Engineer", False), ("Interior Designer", False), ("Senior 2D/UI Artist", False),
    ("Full-Stack Web Developer", False), ("Frontend / UI Engineer", False), ("React Developer", False), ("Accountant", False)])
def test_titles(title, fits):
    assert (DESIGN.title_reason(job(title)) == "") is fits


@pytest.mark.parametrize("where,kept", [("Tbilisi, Georgia (Hybrid)", True), ("თბილისი, ჰიბრიდული (Hybrid)", True), ("London (Hybrid)", False)])
def test_hybrid_only_in_the_own_city(where, kept):
    assert (remove_reason(job("Product Designer", location=where, text="Figma", notes=[OWN]), NOW, 21, DESIGNER) == "") is kept


@pytest.mark.parametrize("where,expected", [
    ("თბილისი, საქართველო", "yes"), ("T'bilisi, Georgia; Warszawa, Poland", "yes"), ("Atlanta, Georgia; Tbilisi, Georgia", "yes"),
    ("Atlanta, Georgia; London, UK", "europe"), ("Atlanta, Georgia; Toronto", "outside"), ("Atlanta, Georgia", "unclear")])
def test_georgia_the_country(where, expected):
    assert classify(where) == expected


def verdict(j, person=DESIGNER, **kw):
    a = {**answer("x"), "role": "product_designer", **kw}
    j.verdict = check(j, a)
    person.judge(j)
    return report.place(j)


def test_sections_for_a_designer():
    assert verdict(job("Product Designer", text="Worldwide"))[0] == report.BEST
    for role in ("other_design", "design_engineer", "research_or_content"):
        assert verdict(job("Designer", text="Worldwide"), role=role, fit=60)[0] == report.LOWER
    assert verdict(job("Designer", text="Worldwide"), role="not_design")[1] == "AI: not a design job"
    assert verdict(job("Product Designer", text="Worldwide"), blocker="Fluent Russian required")[0] == report.LOWER
    j = job("Продуктовый дизайнер", text="Worldwide")
    assert verdict(j)[0] == report.LOWER and "written in Russian" in report.why_lower(j)
    assert verdict(j, replace(DESIGNER, languages=("Russian",)))[0] == report.BEST


def test_requirements_the_ai_only_guessed_do_not_count():
    j = job("UX Designer", location="", text="Гибкое начало рабочего дня.")
    guess = {"reach": "unclear", "location_quote": "", "work_mode": "hybrid", "blocker": "Russian language required implicitly by post language"}
    assert verdict(j, **guess) == (report.CHECK, "")
    real = job("UX Designer", location="", text="Гибрид, офис в Москве.")
    assert verdict(real, **guess)[1] == "AI: office or hybrid"


def test_each_role_has_its_own_answers():
    a = {k: v for k, v in answer("x").items() if k != "frontend_share"}
    assert valid({**a, "role": "ui_ux_designer"}, DESIGN) and not valid({**a, "role": "frontend"}, DESIGN)
    assert "frontend_share" not in json.dumps(schema(DESIGN)) and "frontend_share" in json.dumps(schema(ROLES["developer"]))


# ---------- company feeds ----------

class Feeds:
    """Answers by address; anything else is a 404."""
    def __init__(self, **by): self.by, self.asked = by, []
    def ai_ok(self, url): return True

    def get(self, url, **_):
        self.asked.append(url)
        body = next((v for k, v in self.by.items() if k in url), None)
        kw = {"json": body} if isinstance(body, dict | list) else {"text": body or ""}
        return httpx.Response(200 if body is not None else 404, request=httpx.Request("GET", url), **kw)


def ashby(title, place, days=1):
    return {"title": title, "jobUrl": f"https://jobs.ashbyhq.com/a/{days}", "publishedAt": (NOW - timedelta(days=days)).isoformat(), "location": place, "workplaceType": "Remote"}


def wwr(title="Product Designer", company="Acme", **kw):
    return job(title, company=company, location="Anywhere in the World", source="site:weworkremotely", notes=[UNPROVEN], **kw)


def test_reading_company_feeds():
    since = NOW - timedelta(days=21)
    rss = """<rss xmlns:tt="https://teamtailor.com/locations"><channel><item><title>Senior Product Designer</title><description>&lt;p&gt;Figma&lt;/p&gt;</description>
      <pubDate>%s</pubDate><link>https://s.teamtailor.com/jobs/1</link><remoteStatus>fully</remoteStatus><tt:locations>
      <tt:location><tt:city>T'bilisi</tt:city><tt:country>Georgia</tt:country></tt:location></tt:locations></item></channel></rss>""" % (NOW - timedelta(days=2)).strftime("%a, %d %b %Y %H:%M:%S +0000")
    http = Feeds(ashbyhq={"jobs": [ashby("Product Designer - Remote - EMEA", "United States | Remote"), ashby("Old Designer", "Global", 40)]}, teamtailor=rss)
    a, = companies.read(http, "ashby/a/Acme Labs", since)
    assert (a.title, a.company, a.source, a.location) == ("Product Designer", "Acme Labs", "company:Acme Labs", "United States, Remote")
    b, = companies.read(http, "teamtailor/s", since)
    assert b.location == "T'bilisi, Georgia (Remote)" and classify(b.location) == "yes" and b.text == "Figma"
    with pytest.raises(httpx.HTTPStatusError):
        list(companies.read(http, "lever/gone", since))


def test_workable_repeats_a_job_for_every_country():
    row = {"url": "https://apply.workable.com/j/1", "title": "Fullstack Developer", "description": "React", "published_on": NOW.date().isoformat(), "city": "", "telecommuting": True}
    j, = companies.read(Feeds(workable={"jobs": [{**row, "country": "Poland"}, {**row, "country": "Georgia"}]}), "workable/b/Betby", NOW - timedelta(days=21))
    assert j.location == "Poland; Georgia (Remote)" and classify(j.location) == "yes"


def test_deels_careers_page():
    row = {"ashby_id": "1", "title": "Full Stack \"Hero\" - EMEA", "is_listed": True, "ashby_published_date": NOW.isoformat(), "external_link": "https://jobs.deel.com/deel/job-details/1/application",
           "compensation_tier_summary": "$$60,000 - $100,000 USD", "all_locations": ["Serbia", "Georgia"], "slug": "/x"}
    page = "<script>push(" + json.dumps(json.dumps({"id": 0, "attributes": row}, separators=(",", ":"))) + ")</script>"
    j, = companies.read(Feeds(careers=page), "deel/deel/Deel", NOW - timedelta(days=21))
    assert (j.url, j.location, j.salary) == ("https://jobs.deel.com/deel/job-details/1", "Serbia; Georgia", "$60,000 - $100,000 USD")
    with pytest.raises(ValueError):
        list(companies.read(Feeds(careers="<p>new design</p>"), "deel/deel/Deel", NOW))


def test_epam_opens_only_new_fitting_jobs_and_keeps_those_open_to_georgia():
    row = "<url><loc>https://careers.epam.com/en/vacancy/{}_en</loc><lastmod>{}</lastmod></url>"
    new, old = NOW.date().isoformat(), "2026-01-01"
    ld = lambda *c, **kw: '<script type="application/ld+json">' + json.dumps({"@type": "JobPosting", "title": "AI Engineer", "description": "LLM", "datePosted": new, "applicantLocationRequirements": [{"name": n} for n in c], **kw}) + "</script>"   # noqa: E731
    http = Feeds(sitemap="".join(row.format(*x) for x in [("ai-engineer-blt1", new), ("react-developer-blt2", new), ("senior-react-developer-blt3", new), ("react-developer-blt4", old), ("lead-ai-engineer-blt5", new), ("accountant-blt6", new)]),
                 **{"blt1": ld("Georgia", "Armenia", jobLocationType="TELECOMMUTE"), "blt2": ld("Poland"), "blt3": "closed"})
    j, = epam(http, NOW - timedelta(days=21), ROLES["developer"])
    assert j.location == "Georgia; Armenia (Remote)" and OWN in j.notes and len(http.asked) == 4


def test_a_company_that_disappears_is_a_warning(monkeypatch):
    monkeypatch.setitem(cli.SITES, "himalayas", lambda http, since, role: [job("Product Designer")])
    jobs, _, warnings = cli.collect(Feeds(), {"telegram": [], "sites": ["himalayas"], "companies": ["lever/gone/Gone"]}, NOW - timedelta(days=21), DESIGN)
    assert len(jobs) == 1 and any("failed" in w for w in warnings)


def test_anywhere_needs_proof_from_the_company():
    same, other, stranger = wwr(), wwr("UX Designer"), wwr(company="Nobody")
    http = Feeds(**{"job-board/acme": {"jobs": [ashby("Product Designer", "United States")]}})
    companies.prove(http, [same, other, stranger], NOW, cache := {})
    assert same.location == "United States (Remote)" and OWN in same.notes and classify(same.location) == "outside"
    assert UNPROVEN in other.notes and UNPROVEN in stranger.notes, "another title or company proves nothing"
    assert verdict(other)[0] == report.CHECK
    asked = len(http.asked)
    companies.prove(http, [wwr()], NOW, cache)
    assert len(http.asked) == asked, "asked once a day"


def test_a_relisted_job_gets_the_companys_date():
    old = job("Product Designer", days=2)
    http = Feeds(**{"job-board/acme-x": {"jobs": [ashby("Product Designer", "Global", 72)]}})
    companies.prove(http, [old], NOW, {}, ["ashby/acme-x/Acme"])
    assert remove_reason(old, NOW, 21, DESIGNER).startswith("older")
    fresh = job("Product Designer", days=2)
    http = Feeds(**{"job-board/acme-x": {"jobs": [ashby("Product Designer", "US", 72), ashby("Product Designer", "Global", 3)]}})
    companies.prove(http, [fresh], NOW, {}, ["ashby/acme-x/Acme"])
    assert remove_reason(fresh, NOW, 21, DESIGNER) == "", "the newest opening counts"


def test_the_employer_wins_when_copies_disagree():
    own = job("Product Designer", location="United States", source="company:Acme", url="https://acme.com/1", notes=[OWN], text="short")
    board = job("Product Designer", location="Worldwide", url="https://board.com/1")
    m, = merge([board, own])
    assert m.location == "United States" and OWN in m.notes
    m, = merge([wwr(url="https://w.com/1"), job("Product Designer", location="Poland", url="https://b.com/1")])
    assert m.location == "Poland" and UNPROVEN not in m.notes


# ---------- other sources ----------

def test_cherrydock_cards():
    post = {"id": 1, "url": "https://t.me/ux_jobs/1", "date": NOW.isoformat(), "text": "Product Designer\nSafetyWing\n📍 Remote",
            "links": [["Product Designer", "https://cherrydock.com/j/1/x", 0]]}
    j, = split_post("ux_jobs", post)
    assert (j.title, j.company, j.location) == ("Product Designer", "SafetyWing", "Remote")


def test_awork_opens_only_fitting_jobs():
    day = NOW.date().isoformat()
    row = "<url><loc>https://awork.ge/vacancy/{}</loc><lastmod>" + day + "</lastmod></url>"
    http = Feeds(sitemap=row.format("ui-ux-designer") + row.format("accountant"),
                 designer="<title>Acme - UI/UX Designer</title><body>დეტალები თბილისი Figma</body>")
    j, = awork(http, NOW - timedelta(days=21), DESIGN)
    assert (j.title, j.company, j.location) == ("UI/UX Designer", "Acme", "Tbilisi, Georgia") and len(http.asked) == 2


@pytest.mark.parametrize("robots,ok", [("User-agent: Google-Extended\nDisallow: /", False), ("User-agent: *\nAllow: /", True)])
def test_a_site_closed_to_googles_ai_is_closed_to_us(robots, ok, monkeypatch):
    from urllib.robotparser import RobotFileParser
    rules = RobotFileParser()
    rules.parse(robots.splitlines())
    monkeypatch.setattr(Http, "robots", lambda self, url: (rules, True))
    assert Http().ai_ok("https://a.com/x") is ok


# ---------- two people ----------

def test_a_developer_and_a_designer_get_separate_lists(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    (tmp_path / "state").mkdir()
    monkeypatch.setattr(cli, "collect", lambda http, search, since, role: ([job("React Developer"), job("Product Designer", company="B")], [], []))
    cfg = {**CFG, "search": {"developer": {"telegram": [], "sites": []}, "designer": {"telegram": [], "sites": []}}}

    class Both(FakeAI):
        def ask(self, system, user, form):
            role = "product_designer" if "UI/UX" in system else "frontend"
            return {"jobs": [answer(x["id"], role=role) for x in json.loads(user)]}
    site = Site([("u1", "a@x.com", ME), ("u2", "b@x.com", DESIGNER)])
    go = lambda: cli.search_everyone(site, cfg, None, Both(None), Namespace(**ARGS), NOW)   # noqa: E731
    assert go() == 0 and site.saved == {"u1": [["React Developer"]], "u2": [["Product Designer"]]}


@pytest.mark.parametrize("title,fits", [("AI-Native UI/UX Designer", False), ("Senior AI Creative Producer", False), ("Frontend Engineer & UI Designer", True), ("Design Engineer", True), ("AI Agent Engineer", True)])
def test_ai_in_the_name_does_not_make_a_developer_job(title, fits):
    assert (ROLES["developer"].title_reason(job(title)) == "") is fits
