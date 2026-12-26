"""What each answer on the Profile page does."""
from dataclasses import replace

import pytest
from test_pipeline import CFG, ME, FakeAI, answer
from test_rules import NOW, job

from job_radar import report
from job_radar.cli import pipeline
from job_radar.history import History
from job_radar.pay import below, monthly_eur
from job_radar.profile import Profile, without_contacts
from job_radar.rules import remove_reason
from job_radar.score import check


def section(person, j=None, **kw):
    j = j or job()
    j.verdict = check(j, answer("j0", **kw))
    person.judge(j)
    return report.place(j)[0] or report.place(j)[1]


@pytest.mark.parametrize("mine,fits,lower", [
    ("junior", ["junior", "middle", "unclear"], ["senior", "staff_or_lead"]), ("middle", ["junior", "middle", "senior", "unclear"], ["staff_or_lead"]),
    ("senior", ["middle", "senior", "unclear"], ["junior", "staff_or_lead"]), ("lead", ["middle", "senior", "staff_or_lead", "unclear"], ["junior"])])
def test_level(mine, fits, lower):
    person = replace(ME, level=mine)
    assert {section(person, level=x) for x in fits} == {report.BEST} and {section(person, level=x) for x in lower} == {report.LOWER}


def test_years_may_be_a_little_more_than_mine():
    assert section(ME, years_min=6) == report.BEST and section(ME, years_min=7) == report.LOWER
    assert section(replace(ME, years=1), years_min=4) == report.LOWER and section(replace(ME, years=8), years_min=10) == report.BEST
    j = job()
    assert section(ME, j, years_min=8, level="staff_or_lead") == report.LOWER and report.why_lower(j) == "8+ years; Staff or Lead"


@pytest.mark.parametrize("text,low,high", [
    ("$20/Hour", 2700, 2900), ("от $90K (Middle) / от $100K (Senior)", 7000, 7400), ("€2700 – €3200/month net", 3200, 3200), ("$3200-4500", 3800, 4000),
    ("75,000-125,000 EUR yearly", 10400, 10430), ("€65 000–85 000 в год", 7000, 7100), ("65K€ base salary + additional company bonus", 5400, 5450),
    ("$135-$155k", 11000, 11400), ("£45k-£100k", 9500, 9600), ("50 - 150USD/Hr", 20000, 21000), ("$200,700—$250,900 USD", 18000, 18300),
    ("€80k per year + 401(k), 10% bonus", 6600, 6700), ("4 000 GEL в месяц", 1200, 1300), ("€3.500 per month", 3500, 3500)])
def test_salary_is_read_as_euros_per_month(text, low, high):
    assert low <= monthly_eur(text) <= high


@pytest.mark.parametrize("text", [
    "", "Competitive", "35 - 45 EUR", "922,507-1,153,133 SEK yearly", "3,500,000-7,000,000 INR annual", "R60k/month - R150k/month", "€90-130 per year", "C$90k a year",
    "$12,000", "€3000 per month, $40,000 per year", "300 000 ₽", "3000", "€6,700 - €10,800", "10-15% bonus"])
def test_an_unclear_salary_never_counts_against_a_job(text):
    assert monthly_eur(text) is None and not below(text, 100_000, "EUR")


def test_lowest_salary_lowers_but_never_removes():
    person = replace(ME, min_salary=3000)
    low = job()
    assert section(person, low, salary="€1500 per month") == report.LOWER and "less than your minimum" in report.why_lower(low)
    assert section(person, salary="€2,000 - €3,200 per month") == report.BEST, "the top of the range counts"
    assert section(person, salary="") == report.BEST and section(ME, salary="€100 per month") == report.BEST
    assert section(person, job(salary="$1000/month")) == report.LOWER, "the salary the source gave counts too"


@pytest.mark.parametrize("where", ["Tbilisi", "офис в Тбилиси", "თბილისში", "Hybrid, Tbilisi, Georgia"])
def test_office_work_only_in_my_city(where):
    hybrid, away = replace(ME, work_modes=("remote", "hybrid"), city="Tbilisi"), job(location="", text="Hybrid in our Berlin office")
    here = job(location=where, text="React. Hybrid work from our office.", source="telegram:x")
    assert remove_reason(here, NOW, person=hybrid) == "" and remove_reason(here, NOW, person=ME) == "office or hybrid only"
    assert section(hybrid, here, work_mode="hybrid", reach="unclear", location_quote="") == report.BEST
    assert section(hybrid, away, work_mode="hybrid") == section(ME, here, work_mode="hybrid") == "AI: office or hybrid"
    assert section(hybrid, here, work_mode="office") == "AI: office or hybrid", "hybrid isn't every day"


def test_gemini_gets_no_contacts_salary_or_blocked_companies():
    person = replace(ME, wishes="Write me at sam.k@mail.com or +995 599 12 34 56, 599 12 34 56, t.me/someone, https://me.dev/cv @somebody. Next.js, 3000 - 5000 EUR",
                     skills=("Next.js", "Node.js", "github.com/me"), min_salary=4321, blocked_companies=("Secretcorp",))
    for private in ("@", "599", "995", "t.me", "me.dev", "github", "4321", "Secretcorp"):
        assert private not in person.text, private
    assert "Next.js, Node.js" in person.text and "3000 - 5000 EUR" in person.text and without_contacts("Next.js C++ .NET") == "Next.js C++ .NET"


def test_every_answer_except_blocking_is_a_profile_change():
    row = {"role": "developer", "level": "senior", "years": 4, "skills": ["React"], "languages": ["English"], "work_modes": ["remote"], "city": "Tbilisi",
           "min_salary": None, "salary_currency": "EUR", "blocked_companies": [], "wishes": "", "user_id": "x", "updated_at": "now"}
    mark = Profile.read(row).mark
    assert Profile.read({**row, "blocked_companies": ["A"], "updated_at": "later"}).mark == mark
    for change in ({"min_salary": 1000}, {"years": 5}, {"level": "middle"}, {"wishes": "x"}, {"work_modes": ["remote", "office"]}, {"city": "Batumi"}, {"skills": ["Vue"]}):
        assert Profile.read({**row, **change}).mark != mark
    h = History(":memory:")
    h.remember_profile("a", NOW)
    h.remember_profile("b", NOW)
    assert h.searched("b") and not h.searched("a"), "going back to an older profile is a change"


def test_two_people_get_different_lists_from_the_same_posts(tmp_path):
    posts = lambda: [job("React Dev", salary="$1000/month"), job("Junior React Dev", company="B"), job("Vue Dev", company="C")]   # noqa: E731
    reply = lambda items: {"jobs": [answer(x["id"], level="junior" if "Junior" in x["title"] else "middle") for x in items]}   # noqa: E731
    out = {}
    for person in (replace(ME, blocked_companies=("C",)), replace(ME, level="junior", min_salary=3000)):
        shown, _, _ = pipeline(posts(), History(":memory:"), NOW, CFG, person, None, FakeAI(reply), tmp_path / "c.json", log=lambda *_: None)
        out[person.level] = {s: sorted(j.title for j in v) for s, v in shown.items() if v}
    assert out == {"senior": {report.BEST: ["React Dev"], report.LOWER: ["Junior React Dev"]},
                   "junior": {report.BEST: ["Junior React Dev", "Vue Dev"], report.LOWER: ["React Dev"]}}


@pytest.mark.parametrize("text,kept", [("Удалённая работа или гибрид.", True), ("Remote or hybrid", True), ("Hybrid/Remote", True), ("Hybrid, 3 days in Berlin", False),
                                       ("Hybrid. We have a remote team too", False)])
def test_remote_as_a_choice_is_never_removed_as_hybrid(text, kept):
    assert (section(ME, job(text=f"React. {text}"), work_mode="hybrid") == report.BEST) is kept


@pytest.mark.parametrize("title,where", [
    ("Found no open roles? Apply here!", report.LOWER), ("Always Hiring at REW Technology", report.LOWER), ("General Application - Engineering", report.LOWER),
    ("Don't see the right role? Frontend talent pool", report.LOWER), ("Web Application Developer", report.BEST), ("Open Source React Developer", report.BEST),
    ("Senior Engineer, Talent Platform", report.BEST)])
def test_cv_collections_are_recognised_by_their_title(title, where):
    assert section(ME, job(title)) == where


def test_paid_model_training_is_removed_but_ai_jobs_stay():
    for title in ("Python Coding Specialist - AI Trainer", "Freelance React Developer (AI Trainer)", "Data Annotator"):
        assert remove_reason(job(title), NOW) in ("trains AI models by the task", "not a developer role")
    for title in ("AI Engineer, Training Platform", "AI Engineer", "Frontend Engineer, AI Tutoring App", "ML Engineer (LLM training)"):
        assert remove_reason(job(title), NOW) == "", title
