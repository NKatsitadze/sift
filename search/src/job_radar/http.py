"""Polite HTTP: one shared client, a small per-host delay, retries, and robots.txt checks."""
from __future__ import annotations

import threading
import time
import urllib.robotparser
from urllib.parse import urlsplit

import httpx

AGENT = "job-radar/0.1 (personal job search)"


class Http:
    def __init__(self, delay: float = 0.6, timeout: float = 20):
        self.client = httpx.Client(headers={"User-Agent": AGENT}, timeout=timeout, follow_redirects=True)
        self.delay = delay
        self._next: dict[str, float] = {}
        self._robots: dict[str, tuple] = {}
        self._lock = threading.Lock()
        self._robots_lock = threading.Lock()

    def _wait(self, host: str) -> None:
        with self._lock:
            now = time.monotonic()
            at = max(now, self._next.get(host, 0))
            self._next[host] = at + self.delay
        time.sleep(max(0, at - now))

    def get(self, url: str, tries: int = 3, **kw) -> httpx.Response:
        """GET with retries on network errors, 429 and 5xx. Returns the last response; raises if none arrived."""
        host = urlsplit(url).netloc
        last: Exception | None = None
        resp = None
        for n in range(tries):
            self._wait(host)
            try:
                resp = self.client.get(url, **kw)
                if resp.status_code != 429 and resp.status_code < 500:
                    return resp
                if resp.status_code == 429 and tries < 3:
                    return resp   # an optional page: don't push a site that asks us to slow down
            except httpx.HTTPError as e:
                last = e
            if n < tries - 1:
                time.sleep(1.5 * (n + 1))
        if resp is None:
            raise last or RuntimeError(f"no response from {url}")
        return resp

    def robots(self, url: str) -> tuple[urllib.robotparser.RobotFileParser | None, bool]:
        """(rules, ai_training_allowed) for the URL's site. A missing robots.txt means no rules."""
        p = urlsplit(url)
        base = f"{p.scheme}://{p.netloc}"
        with self._robots_lock:
            if base not in self._robots:
                rules, ai = None, True
                try:
                    r = self.get(base + "/robots.txt", tries=1)
                    if r.status_code == 200:
                        rules = urllib.robotparser.RobotFileParser()
                        rules.parse(r.text.splitlines())
                        ai = ai_allowed(r.text)
                except (httpx.HTTPError, RuntimeError):
                    ai = False   # permission unknown: read it, but don't pass it on
                self._robots[base] = (rules, ai)
            return self._robots[base]

    def allowed(self, url: str) -> bool:
        rules, _ = self.robots(url)
        return rules is None or rules.can_fetch(AGENT, url)

    def ai_ok(self, url: str) -> bool:
        """False when the site keeps its pages away from AI, by a Content-Signal line or by shutting out Google's AI crawler."""
        rules, signal = self.robots(url)
        return signal and (rules is None or rules.can_fetch("Google-Extended", url))


def ai_allowed(robots_txt: str) -> bool:
    """False when a Content-Signal line says no to AI training or AI input.

    Gemini's free tier may train on what we send, so "ai-train=no" rules a site out.
    """
    for line in robots_txt.lower().splitlines():
        if line.strip().startswith("content-signal:"):
            v = line.replace(" ", "")
            if "ai-train=no" in v or "ai-input=no" in v:
                return False
    return True
