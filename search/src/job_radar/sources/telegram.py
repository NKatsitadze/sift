"""Reads public Telegram channels through their web preview (t.me/s/<channel>). No login needed."""
from __future__ import annotations

from datetime import datetime

from bs4 import BeautifulSoup, NavigableString


def parse_page(html: str) -> list[dict]:
    """Posts on one preview page, oldest first. Each has id, date, text and links as (label, url, line number)."""
    out = []
    for wrap in BeautifulSoup(html, "lxml").select(".tgme_widget_message[data-post]"):
        when = wrap.select(".tgme_widget_message_date time[datetime]")
        if not when:
            continue
        body = [b for b in wrap.select(".js-message_text") if not b.find_parent(class_="tgme_widget_message_reply")]
        text, links = _render(body[-1]) if body else ("", [])
        for b in wrap.select("a.tgme_widget_message_inline_button[href]"):
            links.append([b.get_text(" ", strip=True), b["href"], text.count("\n")])
        out.append({
            "id": int(wrap["data-post"].rsplit("/", 1)[1]),
            "url": "https://t.me/" + wrap["data-post"],
            "date": when[-1]["datetime"],
            "text": text,
            "links": links,
        })
    return out


def _render(node) -> tuple[str, list]:
    parts: list[str] = []
    links: list = []

    def walk(n):
        for c in n.children:
            if isinstance(c, NavigableString):
                parts.append(str(c))
            elif c.name == "br":
                parts.append("\n")
            elif c.name == "a" and c.get("href"):
                line = "".join(parts).count("\n")
                walk(c)
                if c["href"].startswith("http"):
                    links.append([c.get_text(" ", strip=True), c["href"], line])
            else:
                walk(c)

    walk(node)
    return "".join(parts), links


def fetch(http, channel: str, since: datetime, max_pages: int = 60) -> tuple[list[dict], str]:
    """All posts since `since`. Returns (posts, warning); the warning is empty when coverage is complete."""
    posts: dict[int, dict] = {}
    before = None
    for _ in range(max_pages):
        r = http.get(f"https://t.me/s/{channel}" + (f"?before={before}" if before else ""))
        if r.status_code != 200:
            return _done(posts, since), f"HTTP {r.status_code}"
        page = parse_page(r.text)
        if not page:
            warn = "no public posts found" if not posts else ""
            return _done(posts, since), warn
        posts.update({p["id"]: p for p in page})
        first = min(page, key=lambda p: p["id"])
        if datetime.fromisoformat(first["date"]) < since or first["id"] <= 1:
            return _done(posts, since), ""
        if before is not None and first["id"] >= before:
            return _done(posts, since), "stopped early: paging did not advance"
        before = first["id"]
    return _done(posts, since), f"stopped after {max_pages} pages, older posts not read"


def _done(posts: dict[int, dict], since: datetime) -> list[dict]:
    return [p for _, p in sorted(posts.items()) if datetime.fromisoformat(p["date"]) >= since]
