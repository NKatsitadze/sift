"""What is sent to the website, without a real database."""

import httpx
import pytest
from test_pipeline import answer
from test_rules import NOW, job

from job_radar import report
from job_radar.normalize import keys
from job_radar.score import check
from job_radar.store import RemoteHistory, Store, item


def judged(j, **kw):
    j.verdict = check(j, answer("j0", **kw))
    return j


def store(handler):
    return Store("https://db.test", "sb_secret_x", httpx.Client(transport=httpx.MockTransport(handler)))


def test_item_carries_the_post_as_limited_text():
    out = item(judged(job(text="Build\x00 things\n\n\n\nwell. " * 900)), report.BEST)
    assert out["job"]["description"].startswith("Build things\n\nwell.") and len(out["job"]["description"]) == 8000
    assert out["match"]["section"] == "best" and out["job"]["posted_on"] == "2026-12-24" and out["reach"] == "yes"


def test_two_roles_behind_one_link_stay_two_jobs():
    a, b = (judged(job(t, url="https://t.me/x/5", company="")) for t in ("React Dev", "AI Dev"))
    c, d = (judged(job(t, url="https://acme.com/jobs/all-roles", notes=["shared-link"])) for t in ("React Dev", "AI Dev"))
    assert len({item(x, report.BEST)["job"]["link_key"] for x in (a, b, c, d)}) == 4


def test_history_reads_every_page_and_knows_what_was_sent():
    old = judged(job())
    rows = [{"key": f"k{i}", "reach": "yes", "sent_at": NOW.isoformat()} for i in range(1000)] + [{"key": sorted(keys(old))[0], "reach": "yes", "sent_at": NOW.isoformat()}]

    def handler(r):
        start = int(r.url.params["offset"])
        return httpx.Response(200, json=rows[start:start + 1000] if "sent_keys" in r.url.path else [])
    h = RemoteHistory(store(handler), "u1")
    assert h.was_sent(old, "yes") and not h.was_sent(job("Something Else", url="https://x.com/new"), "yes") and h.last_run() is None


def test_a_database_error_is_loud_and_keeps_the_key_out_of_the_message():
    s = store(lambda r: httpx.Response(401, json={"message": "bad key"}))
    with pytest.raises(RuntimeError, match="401: bad key") as e:
        s.save("u1", {report.BEST: [judged(job())]}, True, [], [], 90)
    assert "sb_secret" not in str(e.value)
