"""Finding, splitting, merging and removing: the ways a good job could get lost."""
from datetime import datetime, timedelta, timezone

import pytest
from recall import labelled, must_find, telegram_jobs, why

from job_radar.geo import COUNTRY, classify, classify_job
from job_radar.models import Job
from job_radar.normalize import link_key, merge, split_post
from job_radar.rules import remove_reason

NOW = datetime(2026, 12, 25, 12, tzinfo=timezone.utc)


def job(title="Senior Frontend Engineer", days=1, **kw):
    kw = {"source": "site:himalayas", "url": f"https://x.com/jobs/{abs(hash(title))}", "text": "React " * 60,
          "company": "Acme", "location": "Worldwide", **kw}
    return Job(title=title, posted=NOW - timedelta(days=days), **kw)


def test_no_good_labelled_job_is_removed():
    lost = [(x["n"], x["job"]["title"], why(Job.from_dict(x["job"]))) for x in labelled() if x["label"] != "no"]
    assert [r for r in lost if r[2] and not r[2].startswith("older")] == []


def test_every_must_find_job_is_kept():
    for name, jobs in must_find().items():
        assert any(not why(j) for j in jobs), name


@pytest.mark.parametrize("title", ["Software Engineer, Web & Marketing", "Senior AI-Native Engineer", "AI Full Stack Engineer",
                                   "Ведущий Frontend-разработчик", "Product Engineer", "Software Engineer", "Forward Deployed Engineer"])
def test_titles_that_must_stay(title):
    assert remove_reason(job(title), NOW) == ""


@pytest.mark.parametrize("title", ["Sales Manager", "Event Manager", "Product Analyst (iGaming)", "Менеджер по продажам"])
def test_titles_that_go(title):
    assert remove_reason(job(title), NOW) == "not a developer role"


def test_off_topic_title_with_our_stack_is_left_for_the_ai():
    assert remove_reason(job("Shopify Developer", text="Build with React and Next.js"), NOW) == ""
    assert remove_reason(job("Shopify Developer", text="Liquid themes"), NOW) == "different specialism"


def test_age_limit():
    assert remove_reason(job(days=21), NOW) == ""
    assert remove_reason(job(days=22), NOW).startswith("older")
    assert remove_reason(job(days=0, original=NOW - timedelta(days=80)), NOW).startswith("older")   # old job reposted today


def test_digest_becomes_separate_jobs_with_own_links():
    digests = {}
    for j in telegram_jobs():
        if "from-digest" in j.notes:
            digests.setdefault(j.post_url, []).append(j)
    many = [v for v in digests.values() if len(v) >= 3]
    assert many and all(len({j.url for j in v}) > 1 for v in many)


def test_two_roles_at_one_company_stay_separate_and_reposts_merge():
    a, b = job("Senior AI-Native Engineer", company="360dialog"), job("Senior Fullstack Engineer", company="360dialog")
    repost = job("Senior AI-Native Engineer (Remote)", company="360dialog", url="https://other.com/j/9", days=5)
    out = merge([a, b, repost])
    assert len(out) == 2
    assert next(j for j in out if "AI" in j.title).earliest == NOW - timedelta(days=5)


def test_same_link_ignores_tracking():
    assert link_key("https://www.Acme.com/jobs/12/?utm_source=tg") == link_key("https://acme.com/jobs/12")
    assert link_key("https://jobs.ashbyhq.com/acme") == ""   # the whole job board isn't one job


def test_no_ai_site_details_do_not_leak_when_merging():
    a = job(location="", text="short")
    b = job(source="site:remoteok", ai_ok=False, location="SECRET-PLACE", text="long " * 200)
    m = merge([a, b])[0]
    assert m.ai_ok and "SECRET" not in m.location and "long" not in m.text


@pytest.mark.parametrize("where,expected", [
    ("🇦🇱 Albania, 🇦🇲 Armenia + 7 more", "unclear"), ("🇬🇪 Georgia, 🇺🇸 United States", "unclear"), ("Atlanta, Georgia, USA", "unclear"),
    ("Serbia, Georgia, Armenia", "yes"), ("Remote", "unclear"), ("", "unclear"), ("Worldwide", "yes"), ("EMEA", "yes"),
    ("Europe (Remote)", "unclear"), ("European Union", "europe"), ("Poland, Romania", "europe"), ("USA Only", "outside"), ("India", "outside")])
def test_location(where, expected):
    assert classify(where) == expected


def test_contradicting_country_list_is_shown_not_removed():
    assert classify_job("Anywhere in the world", ["Germany"]) == "unclear"


@pytest.mark.parametrize("where,countries,expected", [
    ("Remote", ["GE"], "yes"), ("Remote", ["US", "CA", "PL", "GE"], "yes"), ("Remote", ["DE", "PL"], "europe"), ("Remote", ["US", "IN"], "outside"),
    ("Remote", ["US", "GS"], "outside"),                 # South Georgia is an island near Antarctica
    ("Remote", ["US", "ZZZ"], "unclear"),                # an unknown code is never taken as "US only"
    ("Remote", ["USA"], "outside"), ("Remote", ["Poland", "Georgia"], "yes")])
def test_country_codes(where, countries, expected):
    assert classify_job(where, countries) == expected


def test_a_sites_long_list_for_europe_is_not_a_no():
    """A job board turns "Europe" into 52 codes without Georgia. The employer only said "Europe"."""
    europe = [c for c, n in COUNTRY.items() if classify(n) == "europe"]
    assert len(europe) >= 40 and classify_job("Europe (Remote)", europe) == "unclear" and classify_job("Remote", europe) == "europe"
    assert classify_job("Europe (Remote)", ["DE", "PL"]) == "europe", "a short list was chosen by the employer"


def test_every_country_code_has_one_name():
    assert len(COUNTRY) == 251 and all(COUNTRY.values()) and [c for c, n in COUNTRY.items() if classify(n) == "yes"] == ["GE"]


def test_resume_posts_are_not_jobs():
    post = {"id": 1, "url": "https://t.me/x/1", "date": NOW.isoformat(), "text": "#резюме\nFrontend developer, ищу работу", "links": []}
    assert split_post("x", post)[0].is_article
