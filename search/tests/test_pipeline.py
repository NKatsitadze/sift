"""Pages, AI answers, history and the whole run, without any network."""
import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from recall import telegram_jobs
from test_rules import NOW, job

from job_radar import cli, report
from job_radar.cli import pipeline, remember_first_seen
from job_radar.enrich import article_link, follow_articles, note_unread, page_state, read_page, read_pages
from job_radar.geo import classify_job
from job_radar.history import History
from job_radar.http import ai_allowed
from job_radar.normalize import keys, link_key, merge, norm_company, norm_title, split_post
from job_radar.profile import Profile
from job_radar.rules import blocked_exactly, company_size, concerns, remove_reason
from job_radar.score import QuotaError, by_listing, check, output_text, recheck, score

CFG = {"max_age_days": 21, "history_days": 90, "search": {"developer": {}}, "ai": {"batch": 5}}
ME = Profile("developer", "senior", 4, ("React",))
URL = "https://acme.com/jobs/senior-react-dev"


@pytest.mark.parametrize("status,final,title,body,until,expected", [
    (200, URL, "React dev", "Apply now", None, "open"),
    (404, URL, "", "", None, "closed"),
    (200, URL, "React dev", "This job is no longer accepting applications", None, "closed"),
    (200, URL, "React dev", "Apply", NOW - timedelta(days=1), "closed"),
    (200, "https://acme.com/jobs", "All jobs", "", None, "closed"),
    (403, URL, "", "", None, "blocked"), (503, URL, "", "", None, "blocked"),
    (200, URL, "Just a moment...", "", None, "blocked")])
def test_page_state(status, final, title, body, until, expected):
    assert page_state(status, URL, final, title, body, until, NOW) == expected


class FakeHttp:
    def __init__(self, html="", ai=True, data=None):
        self.html, self.ai, self.data = html, ai, data

    def allowed(self, url): return True
    def ai_ok(self, url): return self.ai

    def get(self, url, **kw):
        body = {"json": self.data} if self.data is not None else {"text": self.html}
        return httpx.Response(200, request=httpx.Request("GET", url), **body)


def ld(**kw):
    return f'<title>Dev</title><script type="application/ld+json">{json.dumps({"@type": "JobPosting", **kw})}</script><p>Apply</p>'


def test_page_gives_full_country_list_and_original_date():
    j = job(url=URL, text="short", location="Albania + 7 more")
    read_page(FakeHttp(ld(datePosted="2026-10-01", applicantLocationRequirements=[{"@type": "Country", "name": n} for n in ("Albania", "Georgia")])), j, NOW)
    assert j.countries == ["Albania", "Georgia"] and j.earliest.month == 10


def test_country_codes_on_a_page_are_read_as_names():
    """A job board writes "US, PL, GE". Only US was understood, so jobs open to Georgia were removed as US-only."""
    def read(*places):
        j = job(url=URL, text="short", location="Remote")
        read_page(FakeHttp(ld(applicantLocationRequirements=list(places))), j, NOW)
        return j.countries, classify_job(j.location, j.countries)
    country = lambda c: {"@type": "Country", "name": c}     # noqa: E731
    assert read(*map(country, ("US", "PL", "GE"))) == (["United States", "Poland", "Georgia"], "yes")
    assert read(country("US"), country("CA")) == (["United States", "Canada"], "outside")
    assert read(country("US"), {"@type": "State", "name": "GA"})[1] == "outside", "the US state"
    cached = {URL: {"at": NOW.isoformat(), "state": "open", "countries": ["DE", "GE"], "company": "", "original": None, "text": ""}}
    read_pages(None, [j := job(url=URL)], NOW, cached)
    assert j.countries == ["Germany", "Georgia"], "pages remembered before this was fixed"


@pytest.mark.parametrize("before,after", [("closed", "closed"), ("open", "blocked")])
def test_a_refused_page_is_judged_by_what_it_said_before(before, after):
    """Some sites refuse now and then. A job one showed as closed last week must not come back as a match."""
    class Refuses(FakeHttp):
        def get(self, url, **kw): return httpx.Response(403, request=httpx.Request("GET", url))
    old = {"at": (NOW - timedelta(days=5)).isoformat(), "state": before, "countries": ["PL", "GE"], "company": "Acme", "text": "",
           "original": (NOW - timedelta(days=30)).isoformat()}
    cache = {URL: dict(old)}
    read_pages(Refuses(), [j := job(url=URL)], NOW, cache)
    assert (j.page_state, j.countries, (NOW - j.earliest).days) == (after, ["Poland", "Georgia"], 30)
    assert cache[URL] == old, "an old note never looks fresh"


def test_page_text_is_kept_only_where_ai_use_is_allowed():
    for ai in (True, False):
        j = job(url=URL, text="short")
        read_page(FakeHttp(ld(description="page words"), ai=ai), j, NOW)
        assert bool(j.page_text) is ai
    assert not ai_allowed("User-agent: *\nContent-Signal: search=yes, ai-train=no") and ai_allowed("User-agent: *")


@pytest.mark.parametrize("names,expected", [(["Germany"], []), (["Georgia", "Serbia"], ["Georgia", "Serbia"])])
def test_workable_office_country_does_not_restrict(names, expected):
    j = job(url="https://apply.workable.com/acme/j/ABC123/", location="Fully Remote")
    read_page(FakeHttp(data={"remote": True, "state": "published", "locations": [{"country": n} for n in names]}), j, NOW)
    assert j.countries == expected and j.page_state == "open"


def answer(i, **kw):
    return {"id": i, "role": "frontend", "frontend_share": 90, "work_mode": "remote", "reach": "worldwide", "location_quote": "Worldwide",
            "years_min": 4, "level": "senior", "salary": "", "blocker": "", "fit": 85, "reason": "ok", **kw}


class FakeAI:
    model = "fake"

    def __init__(self, reply): self.reply, self.calls = reply, 0

    def ask(self, system, user, form):
        self.calls += 1
        return self.reply(json.loads(user))


def good(items): return {"jobs": [answer(x["id"]) for x in items]}
def quota(items): raise QuotaError("limit")
def broken(items): raise RuntimeError("no answer")


def test_invented_quote_makes_location_unclear():
    j = job(location="Remote", text="React job")
    assert check(j, answer("j0", location_quote="open to candidates worldwide"))["georgia"] == "unclear"
    assert check(job(), answer("j0"))["georgia"] == "yes"


def test_ai_cannot_override_a_structured_country_list():
    assert check(job(location="Poland", countries=["Poland"], text="Worldwide team"), answer("j0"))["georgia"] == "europe"


@pytest.mark.parametrize("reply", [quota, broken, lambda items: {"jobs": []}, lambda items: {"jobs": [{"id": "j0"}]}])
def test_ai_failure_never_drops_a_job(reply, tmp_path):
    jobs = [job(f"Frontend Engineer {n}") for n in range(7)]
    warning = score(jobs, FakeAI(reply), "x", 5, tmp_path / "c.json", log=lambda *_: None)
    assert "not scored" in warning
    assert all(report.place(j)[0] == report.CHECK and not j.verdict["scored"] for j in jobs)


def test_jobs_missing_from_the_reply_are_asked_again(tmp_path):
    jobs = [job(f"Frontend Engineer {n}") for n in range(3)]
    ai = FakeAI(lambda items: {"jobs": [answer(x["id"]) for x in items[:1]]})
    assert score(jobs, ai, "x", 5, tmp_path / "c.json", log=lambda *_: None) == "" and ai.calls == 3
    score(jobs, ai, "x", 5, tmp_path / "c.json", log=lambda *_: None)
    assert ai.calls == 3   # second time comes from the cache


def test_no_ai_jobs_are_never_sent(tmp_path):
    ai = FakeAI(good)
    score([job(ai_ok=False)], ai, "x", 5, tmp_path / "c.json", log=lambda *_: None)
    assert ai.calls == 0


def test_answer_is_found_in_any_wrapper():
    assert json.loads(output_text({"steps": [{"type": "thought", "text": "hm"}, {"type": "model_output", "content": [{"type": "text", "text": '{"jobs":[]}'}]}]})) == {"jobs": []}


def run(jobs, history, now, tmp_path, reply=good):
    shown, removed, _ = pipeline(jobs, history, now, CFG, ME, None, FakeAI(reply), tmp_path / "c.json", log=lambda *_: None)
    return [j for v in shown.values() for j in v], removed


def test_second_run_sends_nothing(tmp_path):
    h = History(":memory:")
    fresh = lambda: [job(), job("AI Engineer", url="https://x.com/jobs/2")]
    first, _ = run(fresh(), h, NOW, tmp_path)
    h.save(first, NOW, 90)
    again, removed = run(fresh() + [job(url="https://repost.com/j/77")], h, NOW + timedelta(days=1), tmp_path)
    assert len(first) == 2 and again == [] and all(r == "already sent" for _, r in removed)


def test_georgia_version_of_a_job_is_not_lost(tmp_path):
    poland = lambda: job(url="https://f.com/j/1", location="Poland", text="React in Poland " * 40)
    georgia = lambda: job(url="https://f.com/j/2", location="Bulgaria, Georgia, Poland")
    both = merge([poland(), georgia()])          # posted together: the usable version wins
    assert len(both) == 1 and "Georgia" in both[0].location and both[0].url.endswith("/2")
    h = History(":memory:")                      # posted later: sent once more, then never again
    europe = lambda items: {"jobs": [answer(x["id"], reach="eu_or_named_european_countries", location_quote="Poland") for x in items]}
    h.save(run([poland()], h, NOW, tmp_path, europe)[0], NOW, 90)
    assert run([poland()], h, NOW, tmp_path)[0] == []
    again, _ = run([georgia()], h, NOW, tmp_path, lambda items: {"jobs": [answer(x["id"], reach="georgia_named", location_quote="Georgia") for x in items]})
    assert len(again) == 1 and "resent" in again[0].notes
    h.save(again, NOW, 90)
    assert run([georgia()], h, NOW, tmp_path)[0] == [] and run([poland()], h, NOW, tmp_path)[0] == []


def test_three_weeks_of_daily_runs(tmp_path):
    """No job is sent twice, and a job is only ever held back because the same role was sent."""
    start = max(j.posted for j in telegram_jobs()) - timedelta(days=21)
    h, sent, held = History(":memory:"), [], []
    for d in range(22):
        now = start + timedelta(days=d)
        since = now - timedelta(days=22 if d == 0 else 3)
        shown, removed = run([j for j in telegram_jobs() if since <= j.posted <= now], h, now, tmp_path)
        h.save(shown, now, 90)
        sent += shown
        held += [j for j, r in removed if r == "already sent"]
    seen = set()
    for j in sent:
        assert "resent" in j.notes or not keys(j) & seen, j.title
        seen |= keys(j)
    assert len(sent) > 200
    links, roles = {link_key(u) for j in sent for u in [j.url, *j.links]}, {(norm_company(j.company), norm_title(j.title)) for j in sent}
    texts = {j.text[:300] for j in sent}
    lost = [j for j in held if link_key(j.url) not in links and (norm_company(j.company), norm_title(j.title)) not in roles and j.text[:300] not in texts]
    assert lost == [], [(j.title, j.company, j.post_url) for j in lost]


def test_a_ban_message_is_not_an_open_job():
    assert page_state(200, URL, URL, "", "Your IP address, 1.2.3.4, has been blocked.", None, NOW) == "blocked"


def test_a_site_that_keeps_refusing_is_left_alone():
    class Refusing(FakeHttp):
        calls = 0

        def get(self, url, **kw):
            Refusing.calls += 1
            return httpx.Response(403, request=httpx.Request("GET", url), text="no")
    jobs = [job(f"Dev {n}", url=f"https://acme.com/jobs/{n}") for n in range(30)]
    read_pages(Refusing(), jobs, NOW)
    assert Refusing.calls == 4 and all(j.page_state == "blocked" for j in jobs)


def test_half_read_source_keeps_its_jobs(monkeypatch):
    def reader(http, since, role):
        yield job(days=0)
        raise ValueError("feed broke")
    monkeypatch.setitem(cli.SITES, "fake", reader)
    jobs, _, warnings = cli.collect(None, {"telegram": [], "sites": ["fake"]}, NOW - timedelta(days=1))
    assert len(jobs) == 1 and "feed broke" in warnings[0]


def test_blocked_company_is_never_shown(tmp_path):
    jobs = [job("Dev A", company="zebra1"), job("Dev B", company="Zebra1 Inc."), job("Dev C", company="", text="zebra1 is hiring a React dev"),
            job("Dev D", company="", url="https://alignlist.com/jobs/zebra1-dev-d"), job("Dev E", company="Zebra10")]
    shown, removed, _ = pipeline(jobs, History(":memory:"), NOW, {**CFG, "search": {"developer": {"exclude_companies": ["zebra1"]}}}, ME, None, FakeAI(good), tmp_path / "c.json", log=lambda *_: None)
    assert [j.title for v in shown.values() for j in v] == ["Dev E"]
    assert {r for _, r in removed} == {"company you blocked"}


@pytest.mark.parametrize("words,expected", [("Remote work", "unclear"), ("Headquarters: Remote - United States", "unclear"),
                                            ("Remote (Europe)", "unclear"), ("Remote from any country", "yes"), ("принимают отовсюду", "yes")])
def test_a_real_quote_must_also_prove_the_claim(words, expected):
    assert check(job(location="", text=f"React job. {words}"), answer("j0", location_quote=words))["georgia"] == expected


def test_us_only_text_beats_an_anywhere_label():
    j = job(location="Anywhere in the World", countries=["Georgia", "Poland"], text="Headquarters: Remote - United States. React.")
    assert check(j, answer("j0", location_quote="Remote - United States"))["georgia"] == "unclear"
    assert check(job(location="UK", countries=["Anywhere"], text="x"), answer("j0", location_quote=""))["georgia"] == "unclear"


def test_every_merged_copy_is_remembered(tmp_path):
    """Three posts joined through shared links or titles: none of them may come back alone."""
    def copies():
        return [job("AI Dev", url="https://a.com/j/1", text="long " * 100), job("AI Dev", url="https://b.com/j/2"), job("ML Dev", url="https://b.com/j/2")]
    h = History(":memory:")
    first, _ = run(copies(), h, NOW, tmp_path)
    h.save(first, NOW, 90)
    assert len(first) == 1
    for c in copies():
        assert run([c], h, NOW, tmp_path)[0] == [], c.title


def test_location_is_judged_again_after_the_page_is_read(tmp_path):
    j = job(location="UK", text="We publish in EMEA. React. " * 60)
    j.verdict = check(j, answer("j0", reach="emea_or_european_time_zone", location_quote="We publish in EMEA"))
    assert j.verdict["georgia"] == "unclear"
    j.countries = ["United Kingdom"]
    recheck(j)
    assert j.verdict["georgia"] == "europe"
    us = job(location="Anywhere in the World", countries=["Georgia"], text="Remote - United States")
    us.verdict = check(us, answer("j0", location_quote="Remote - United States"))
    recheck(us)
    assert us.verdict["georgia"] == "unclear"


ARTICLE = ('<article><h1>Dev</h1><a href="https://t.me/+channel">Digital nomads</a><p>We are a team of 6 people.</p>'
           '<a href="https://hr.linkedin.com/jobs/view/dev-at-acme-450599?trk=x">apply</a></article><a href="mailto:dmca@telegram.org">x</a>')


class ArticleHttp(FakeHttp):
    """telegra.ph can't be reached, its other address can."""
    def get(self, url, **kw):
        self.asked = [*getattr(self, "asked", []), url]
        if "telegra.ph" in url:
            raise httpx.ConnectError("no such host")
        return super().get(url, **kw)


def article_job(n=1):
    return job(url=f"https://telegra.ph/Dev-12-2{n}", post_url="https://t.me/chan/5", text="short", company="Acme", source="telegram:chan")


def test_telegraph_link_becomes_the_real_apply_link():
    http, cache, a, b = ArticleHttp(ARTICLE), {}, article_job(1), article_job(2)
    old = keys(article_job(1))
    follow_articles(http, [a, b], NOW, cache)
    assert a.url.startswith("https://hr.linkedin.com/jobs/view/") and a.page_state == "unchecked" and "team of 6" in a.page_text
    assert old <= keys(a), "a job sent under the old link must still count as sent"
    assert sum("telegra.ph" in u for u in http.asked) == 1, "an address that doesn't work is tried once"
    follow_articles(FakeHttp("must not be read"), [again := article_job(1)], NOW, cache)
    assert again.url == a.url


@pytest.mark.parametrize("html", ["<article>No link</article>", '<article><a href="https://t.me/+x">Our channel</a></article>', "nothing"])
def test_article_without_a_job_link_opens_the_telegram_post(html):
    follow_articles(FakeHttp(html), [j := article_job()], NOW)
    assert j.url == "https://t.me/chan/5"


def test_companies_blocked_on_the_website_match_the_whole_name_only():
    assert blocked_exactly(job(company="Kake Inc."), ["kake"])
    assert not blocked_exactly(job(title="Remote React Developer", company="Acme"), ["Remote"])
    assert not blocked_exactly(job(company=""), ["", "Ltd"])


@pytest.mark.parametrize("text,size", [
    ("Company size: 1-10 employees", 10), ("Company size: 11-50", 50), ("We're a team of 6 people", 6), ("We are a small team of 8", 8),
    ("We're a ~30 person post Series A team", 30), ("Нас сейчас 7 человек", 7), ("We're a team of 400+ people", 0), ("We are a team of 5-20", 0),
    ("You'll join a team of 5 engineers", 0), ("a team of 3 Senior Full Stack Developers", 0), ("Sell to offices of 5–100 people", 0),
    ("We are a team of 4 within Google. We are 2000 people", 2000), ("We are 10 years old", 0), ("company size: 1,000+", 0)])
def test_company_size_only_when_the_post_says_so(text, size):
    assert company_size(job(text=text)) == size


def test_very_small_companies_are_lower_priority():
    j = job(text="We're a team of 6 people", location="Worldwide")
    j.verdict = {**answer("x"), "scored": True, "georgia": "yes"}
    assert report.place(j) == (report.LOWER, "") and "very small company" in report.why_lower(j)
    j.text = "We're a team of 60 people"
    assert report.place(j) == (report.BEST, "")


def test_a_rejected_job_is_not_judged_again_until_the_profile_changes(tmp_path):
    h, j = History(tmp_path / "h.db"), job(url="https://acme.com/jobs/dev-1", company="Acme", title="Dev")
    h.reject([j], NOW, "me")
    assert h.was_rejected(j, "me") and not h.was_rejected(j, "me, changed")
    assert not h.was_sent(j, "yes") and h.seen(j) == ""
    assert not h.was_rejected(job(url="https://acme.com/jobs/dev-2", company="Acme", title="Dev"), "me"), "same title, another posting"
    h.reject([k := job(url="https://t.me/a/1", company="Beta", title="Dev")], NOW, "me")
    assert h.was_rejected(k, "me")


def test_a_refused_page_is_never_a_confirmed_match():
    jobs = [job(url=f"https://closed.example/jobs/{i}", location="Work anywhere") for i in range(3)] + [job(url="https://www.linkedin.com/jobs/view/1")]
    for j in jobs:
        j.page_state, j.verdict = "blocked", {**answer("x"), "scored": True, "georgia": "yes"}
    warnings = note_unread(jobs)
    assert len(warnings) == 1 and warnings[0].startswith("closed.example")
    assert [report.place(j)[0] for j in jobs] == [report.CHECK] * 3 + [report.BEST]
    assert report.warnings(jobs[0], report.CHECK)[0] == ("May already be closed: closed.example doesn't let us open its pages. "
                                                         "Check that it's still open and where you can work from")
    jobs[0].countries = ["Georgia"]
    assert report.place(jobs[0])[0] == report.BEST
    assert report.warnings(jobs[0], report.BEST)[0].endswith("Check that it's still open"), "said for every job we couldn't open"


def test_a_channel_slogan_is_not_the_jobs_location():
    post = {"id": 1, "url": "https://t.me/remote_job_frontend/1", "date": "2026-12-24T08:00:00+00:00",
            "text": "React: Remote\n100% remote jobs, Work anywhere.\n\n- Dev at Acme", "links": [["Dev at Acme", "https://telegra.ph/Dev-12-24", 3]]}
    [j] = split_post("remote_job_frontend", post)
    assert j.location == "Remote"
    _, text = article_link('<article><a href="https://t.me/+x">Digital nomads. Work from anywhere</a><p>Company: Acme</p><a href="https://acme.com/jobs/dev">apply</a></article>')
    assert "anywhere" not in text and "Acme" in text


@pytest.mark.parametrize("url,georgia,section", [
    ("https://hr.linkedin.com/jobs/view/1", "unclear", "LOWER"), ("https://www.linkedin.com/jobs/view/1", "unclear", "CHECK"),
    ("https://hr.linkedin.com/jobs/view/1", "yes", "CHECK"), ("https://ge.linkedin.com/jobs/view/1", "yes", "BEST")])
def test_linkedin_country_site_lowers_a_job_but_never_removes_it(url, georgia, section):
    j = job(url=url)
    j.verdict = by_listing(j, {**answer("x"), "scored": True, "georgia": georgia})
    assert report.place(j) == (getattr(report, section), "")
    if section == "LOWER":
        assert "Croatia" in report.why_lower(j)


@pytest.mark.parametrize("text,flag", [
    ("You report to the founder.", True), ("We're a pre-seed startup", True), ("Stradem is an early-stage startup building Digital Twins", True), ("Work closely with the founders", False),
    ("You've been a founding engineer, or early enough somewhere", False), ("candidates at the early stage of the recruitment process", False),
    ("Experience at an early-stage company, shipping whatever", False), ("Our founding team has strong experience", False)])
def test_early_stage_means_the_company_itself(text, flag):
    assert report.early(job(text=text)) is flag


@pytest.mark.parametrize("text,flag", [
    ("Ability to work on either CST timezone", True), ("Location: Worldwide (US business hours)", True), ("overlap with North American time zones", True),
    ("Our tribe works in the Eastern European Time Zone (EET)", False), ("We help us grow. Flexible hours", False), ("CET timezone", False)])
def test_us_hours_are_mentioned(text, flag):
    assert bool(concerns(job(text=text))) is flag


def test_cv_collections_are_lower():
    assert report.evergreen(job(text="Формирование кадрового резерва разработчиков")) and not report.evergreen(job(text="insights into our talent pool"))


def test_a_relisted_job_keeps_its_first_date(tmp_path):
    f, url = tmp_path / "seen.json", "https://himalayas.app/companies/a/jobs/dev"
    remember_first_seen([job(url=url, days=5)], f, NOW)
    later = NOW + timedelta(days=60)
    remember_first_seen([j := job(url=url, days=-60)], f, later)
    assert j.earliest == NOW - timedelta(days=5) and remove_reason(j, later).startswith("older")
    remember_first_seen([other := job("AI Developer", url=url, days=-60)], f, later)
    assert other.earliest == later      # another role behind the same link is new


def test_a_recruiters_rewritten_post_is_the_same_job():
    """No company, other words, another language: only the title and the contact stay."""
    def post(title, text, source="telegram:demo_jobs", n=1):
        return job(title, text=text, source=source, url=f"https://t.me/demo_jobs/{n}", company="")
    title = "Tech Lead / ERP Architect (Python, PostgreSQL)"
    old = post(title, "An international group is looking for a technical leader. " * 3 + "CV: Anna@example.com")
    new = post("Tech Lead / ERP Architect | Python, PostgreSQL", "Международный холдинг ищет технического лидера. " * 3 + "anna@example.com, @anna_hires", n=2)
    assert len(merge([old, new])) == 1
    history = History(":memory:")
    old.verdict = {"georgia": "yes"}
    history.save([old], NOW, 90)
    assert history.was_sent(new, "yes")

    apart = [
        (post(title, "One text here, long enough to count. " * 3 + "@anna_hires"), post(title, "Another text, also long enough to count. " * 3 + "@boris_hires", n=2)),  # two recruiters
        (post("Senior Frontend Developer", "First client, a bank with its own app. " * 3 + "@anna_hires"), post("Senior Frontend Developer", "Second client, a game studio. " * 4 + "@anna_hires", n=2)),
        (post("We are looking for a developer to join our team", "First client, a bank. " * 5 + "@anna_hires"), post("We are looking for a developer to join our team", "Second client, a studio. " * 5 + "@anna_hires", n=2)),
        (post(title, "First client, a bank. " * 5 + "More jobs: @demo_jobs"), post(title, "Second client, a studio. " * 5 + "More jobs: @demo_jobs", n=2)),  # the channel's own name is no contact
    ]
    for a, b in apart:
        assert len(merge([a, b])) == 2, a.title
