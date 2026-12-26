"""Turns raw Telegram posts into Job records (splitting digests) and merges duplicates."""
from __future__ import annotations

import html
import re
from datetime import datetime, timezone
from urllib.parse import parse_qsl, unquote, urlsplit

from . import geo
from .models import OWN, UNPROVEN, Job

EMOJI = re.compile(r"[\U0001F000-\U0001F1E5\U0001F200-\U0001FAFF\u2190-\u21FF\u2300-\u27BF\u2B00-\u2BFF\uFE0F\u200d]")
GENERIC = re.compile(r"^\W*(?:тут|здесь|сюда|link|ссылк\w*|apply\w*|откликнуться.*|подробн\w*.*|читать.*|job description\.?|description|full description.*|описание.*"
                     r"|.*post on linkedin.*|.*пост\w* на linkedin.*|company'?s post.*|посмотреть.*|view.*|details|.*job description & apply.*)\W*$", re.I)
APPLY = re.compile(r"тут|здесь|apply|отклик|job description|описание вакансии|full description|подробн", re.I)
SKIP_HOST = re.compile(r"(?:^|\.)(?:t\.me|telegram\.me|telegram\.org|vk\.com|max\.ru|instagram\.com|youtube\.com|youtu\.be|facebook\.com|x\.com|twitter\.com)$", re.I)
ATS = re.compile(r"ashbyhq|greenhouse|grnh\.se|lever\.co|workable|recruitee|smartrecruiters|personio|bamboohr|teamtailor|breezy|huntflow|wantapply|djinni"
                 r"|findmyremote\.ai/companies/.+/jobs|/jobs?/|/careers?/|/vacanc|/position|/o/|telegra\.ph|linkedin\.com/jobs", re.I)
CV = re.compile(r"#(?:резюме|cv|resume|opentowork|ищуработу)\b|^\W*резюме\b|\bищу (?:работу|удал)|\bopen to work\b|willing to relocate:|^\W*(?:hi|hello)\b.{0,20}\bi'?m an? ", re.I)
HIRING = re.compile(r"vacanc|ваканс|hiring|we're looking|looking for|ищем|ищет|требован|requirement|обязанност|responsibilit|remote work|on-site|hybrid|задач|опыт|#job\b", re.I)


def clean_url(url: str) -> str:
    url = html.unescape(html.unescape(url))
    p = urlsplit(url)
    if p.netloc.endswith("linkedin.com") and p.path.startswith("/safety/go"):
        target = dict(parse_qsl(p.query)).get("url")
        if target:
            return clean_url(unquote(target))
    return url


def link_key(url: str) -> str:
    """Same page, same key: tracking codes, case, 'www' and trailing slashes don't matter."""
    p = urlsplit(clean_url(url))
    host = re.sub(r"^(?:www|[a-z]{2})\.(?=linkedin\.com|remoteok|we|working|himalayas|jobicy)", "", p.netloc.lower().removeprefix("www."))
    path = re.sub(r"/(?:apply|application)?/?$", "", p.path)
    keep = [f"{k}={v}" for k, v in parse_qsl(p.query) if k.lower() in {"id", "gh_jid", "jid", "job", "jobid", "vacancy", "start"}]
    if len(path.strip("/")) < 2 and not keep:
        return ""   # a home page identifies a company, not a job
    if re.fullmatch(r"/(?:careers?|jobs?|vacancies|about|remote-jobs)", path, re.I) and not keep:
        return ""
    if re.search(r"ashbyhq|greenhouse|lever\.co|workable|recruitee", host) and len(path.strip("/").split("/")) < 2 and not keep \
            and not host.startswith(("grnh",)):
        return ""   # the company's whole job board
    return host + (path if host == "lnkd.in" else path.lower()) + ("?" + "&".join(sorted(keep)) if keep else "")


def norm_title(t: str) -> str:
    t = EMOJI.sub(" ", t.lower())
    t = re.sub(r"\((?:[mwfdxhж]\s*[/|]\s*)+[mwfdxhж]\)|\b(?:100%|fully|remote|worldwide|full[- ]time|contract|удал[её]нно|удал[её]нка)\b", " ", t)
    t = re.sub(r"front[- ]end", "frontend", re.sub(r"full[- ]?stack", "fullstack", re.sub(r"back[- ]end", "backend", t)))
    return " ".join(re.findall(r"[\w+#.]+", t.replace(".js", "js")))


def norm_company(c: str) -> str:
    c = re.sub(r"\b(?:inc|ltd|llc|gmbh|corp|corporation|limited|ag|sa|srl|oü|company|co)\b\.?", " ", c.lower())
    c = re.sub(r"\.(?:com|ai|io|co|app|dev|net)\b", "", c)
    return re.sub(r"[^\w]", "", c)


def hidden_company(c: str) -> bool:
    return norm_company(c) in {"", "nda", "нда", "confidential", "stealth", "stealthstartup"}


FILLER = set("""a an and are at for hiring in is join looking of on or our seeking team the to urgent urgently vacancy we with you
    в во для и ищем ищет ищу команду компанию к ко мы на нужен нужна вакансия срочно по с""".split())


def _recruiter_keys(job: Job, title: str) -> set[str]:
    """A recruiter who hides the company may post one job again in other words, even in another language. The contact and the title stay.

    Only for a long, specific title: "Senior Frontend Developer" from the same recruiter may be a job at another company."""
    if not job.source.startswith("telegram:") or len(set(title.split()) - FILLER) < 5:
        return set()
    channel = job.source.split(":", 1)[1].lower()
    found = {c.lower().strip(".-") for c in re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+|(?<![\w.])@\w{4,}", job.text)}
    return {f"recruiter:{c}|{title}" for c in found if c.lstrip("@") != channel}


def keys(job: Job) -> set[str]:
    """Every identity this job is known by. Two jobs sharing any key are the same job."""
    out = set(job.aliases)
    title = norm_title(job.title)
    shared = "shared-link" in job.notes   # one link announcing several roles needs the title as well
    # Only the apply link counts: a post may also link to the company's whole job board.
    k = link_key(job.url)
    if k and not SKIP_HOST.search(urlsplit(job.url).netloc):
        out.add(f"link:{k}" + (f"|{title}" if shared else ""))
    if not hidden_company(job.company) and title:
        out.add(f"role:{norm_company(job.company)}|{title}")
    else:
        body = "".join(re.findall(r"\w", job.text.lower()))[:400]
        if len(body) > 80:
            out.add(f"text:{body}")
        out |= _recruiter_keys(job, title)
    if not out:
        out.add(f"post:{job.post_url or job.url}|{title}")
    return out


# ---------- Telegram posts -> jobs ----------

def _strip(line: str) -> str:
    return re.sub(r"\s+", " ", EMOJI.sub(" ", line)).strip(" -•·*▫◾—–|:\t\u200b")


def _external(links) -> list[tuple[str, str, int]]:
    out = []
    for label, url, line in links:
        url = clean_url(url)
        if not SKIP_HOST.search(urlsplit(url).netloc.lower()):
            out.append((label, url, line))
    return out


def _best(links) -> str:
    """The most useful link to apply: a labelled job link, then a known job page, then anything."""
    for test in (lambda l, u: APPLY.search(l) and ATS.search(u), lambda l, u: ATS.search(u),
                 lambda l, u: APPLY.search(l), lambda l, u: True):
        for label, url, _ in links:
            if test(label, url) and (link_key(url) or test(label, url) is True):
                return url
    return ""


def split_title(line: str, slash: bool = False) -> tuple[str, str]:
    """'Role / Company', 'Role в Company', 'Role @ Company', 'Role at Company' -> (role, company).

    Only some channels use ' / ' before the company; elsewhere it joins two role names."""
    line = _strip(line)
    for sep in (r" @ ", r" / (?!.* / )", r" в (?!.* в )", r" at (?!.* at )"):
        m = re.search(sep, line) if slash or sep[1] != "/" else None
        if m and m.start() > 3:
            role, comp = line[:m.start()], re.split(r"\s+[—–-]\s+", line[m.end():])[0]
            if sep[1] == "/" and re.match(r"(?:senior|middle|lead|staff|junior|remote|backend|frontend|full)", comp, re.I):
                continue
            if sep == r" at " and (re.search(r"[!?:,]", role) or len(comp.split()) > 6 or re.search(r",.*\bwe\b", comp)):
                continue   # an ordinary sentence, not "Role at Company"
            return role.strip(), comp.strip(" .")[:60]
    return line, ""


def _from_slug(url: str) -> str:
    m = re.search(r"wantapply\.com/[\w-]+?-at-([\w-]+?)(?:-\d+)?/?(?:\?|$)", url)
    return m.group(1).replace("-", " ") if m else ""


def _location(text: str) -> str:
    """The sentence or line that states where the job can be done, or '' when none is recognisable."""
    # "Remote work or on-site (Tallinn)": the brackets belong to the office, so remote is unrestricted.
    m = re.search(r"(?:remote work|удал[её]нная работа)\s*\(([^)]*)\)", text, re.I)
    if m:
        return m.group(1)
    if re.search(r"remote work\b|удал[её]нная работа\b", text, re.I):
        return "Remote"
    m = re.search(r"^\W*(?:location|locations|локация|формат работы|город|гео)\W*[:：]\s*(.+)$", text, re.I | re.M)
    if m:
        return m.group(1)[:300]
    for line in text.split("\n")[1:7]:
        if len(line) < 260 and re.search(r"remote|удал[её]н|📍|🌍|worldwide|офис|гибрид|hybrid|on-?site", line, re.I):
            return line.strip()
    return ""


def split_post(channel: str, post: dict) -> list[Job]:
    """One post can hold one job, several, or none (then a single record with is_article=True)."""
    text, posted = post["text"].strip("\n"), datetime.fromisoformat(post["date"])
    offset = len(post["text"]) - len(post["text"].lstrip("\n"))
    links = [(l, u, n - offset) for l, u, n in _external(post["links"])]
    lines = text.split("\n")
    slash = channel.startswith("opento")
    base = dict(source=f"telegram:{channel}", posted=posted, post_url=post["url"])

    def make(title, body, ls, company="", location=None, original=None, notes=()):
        url = _best(ls) or post["url"]
        return Job(**base, title=title[:200], company=company or _from_slug(url), text=body.strip(), url=url,
                   links=list(dict.fromkeys(u for _, u, _ in ls)), original=original,
                   location=_location(body) if location is None else location, notes=list(notes))

    if not text or CV.search("\n".join(lines[:6])):
        return [Job(**base, title=_strip(lines[0])[:200] if text else "(no text)", text=text, url=post["url"], is_article=True)]

    # "Title @ Company" blocks (Find My Remote)
    if channel.startswith("findmyremote"):
        starts = [n for n, l in enumerate(lines) if re.search(r"\S @ \S", l) and "Find My Remote" not in l]
        out = []
        for a, b in zip(starts, [*starts[1:], len(lines)]):
            body = "\n".join(lines[a:b])
            role, company = lines[a].rsplit(" @ ", 1)
            loc = re.search(r"Locations?:\s*(.+)", body)
            day = re.search(r"Posted:\s*(\d{1,2} \w{3} \d{4})", body)
            out.append(make(_strip(role), body.split("Find more categories")[0], [x for x in links if a <= x[2] < b], company.strip(),
                            loc.group(1).strip() if loc else "",
                            datetime.strptime(day.group(1), "%d %b %Y").replace(tzinfo=timezone.utc) if day else None))
        if out:
            return out
        return [Job(**base, title=_strip(lines[0])[:200], text=text, url=post["url"], is_article=True)]

    # "Title: ... / Company name: ..." cards
    field = lambda name: (re.search(rf"^{name}:\s*(.+)$", text, re.M) or [None, ""])[1].strip()
    if field("Title") and field("Company name"):
        day = field("Published time")
        loc = field("Location") + (f" (not open to: {field('Forbidden locations')})" if field("Forbidden locations") else "")
        return [make(field("Title"), text, links, field("Company name"), field("Location") or loc,
                     datetime.fromisoformat(day).replace(tzinfo=timezone.utc) if re.fullmatch(r"\d{4}-\d\d-\d\d", day) else None)]

    # "Title / Company / 📍Place" cards (Cherrydock)
    if channel == "ux_jobs" and len(lines) == 3 and links and max(map(len, lines)) < 120:
        return [make(_strip(lines[0]), text, links, _strip(lines[1])[:60], _strip(lines[2]))]

    # Several roles announced together: "🔹 Role A / 🔹 Role B / company text"
    marks = [n for n, l in enumerate(lines) if l.lstrip().startswith("🔹")]
    if len(marks) >= 2 and marks[-1] <= len(marks) + 3:
        rest = "\n".join(lines[marks[-1] + 1:])
        company = _company_sentence(lines[marks[-1]] + "\n" + rest)
        out = []
        for i, n in enumerate(marks):
            own = [x for x in links if x[2] == n]
            shared = [x for x in links if x[2] > marks[-1]]
            role, comp = split_title(lines[n], slash)
            out.append(make(role, lines[n] + "\n" + rest, own or shared, comp or company, notes=() if own else ("shared-link",)))
        return out

    # Digests: three or more lines that each carry their own titled link
    titled = {}
    for label, url, n in links:
        if 0 <= n < len(lines) and len(_strip(label)) > 5 and not GENERIC.match(label) and (ATS.search(url) or re.match(r"\s*(?:[-•\d]|\W)*", lines[n]).end() > 0):
            if _strip(lines[n]).startswith(_strip(re.sub(r"^\d+\W+", "", label))[:12]) or re.match(r"\s*(?:\d+[.)]|[-•▫◾])", lines[n]):
                titled.setdefault(n, url)
    more = next((n for n, l in enumerate(lines) if re.search(r"другие вакансии|other (?:open )?(?:roles|vacancies|jobs)", l, re.I)), None)
    main_titled = {n: u for n, u in titled.items() if more is None or n < more}
    if len(main_titled) >= 3 or (channel == "remote_job_frontend" and titled):
        ns = sorted(titled)
        out = []
        for a, b in zip(ns, [*ns[1:], len(lines)]):
            body = "\n".join(lines[a:b])
            role, company = split_title(re.sub(r"^\s*\d+[.)]\s*", "", lines[a]), slash)
            slug = _from_slug(titled[a])
            loc = lines[a + 1].strip() if a + 1 < b and re.search(r"\w", lines[a + 1]) else ""
            # The channel's own heading ("100% remote jobs, Work anywhere") is a slogan, not a fact about this job.
            if not loc and re.search(r"удал[её]нк|remote", " ".join(lines[:min(ns)]), re.I):
                loc = "Remote"
            out.append(make(role, body, [x for x in links if a <= x[2] < b and x[1] == titled[a]] or [("", titled[a], a)], slug or company, loc,
                            notes=("from-digest",)))
        return out

    # One job. Skip hashtag and greeting lines to find its title.
    content = [n for n, l in enumerate(lines) if _strip(l) and not re.fullmatch(r"\W*(?:#[\w-]+\W*)+", l)]
    if not content:
        return [Job(**base, title="(only hashtags)", text=text, url=post["url"], is_article=True)]
    first = content[0]
    company = ""
    if channel in ("job_web3", "job_react", "ai_rabota") and len(content) > 1:
        company, title = _strip(lines[first]), _strip(lines[content[1]])
    else:
        title, company = split_title(lines[first], slash)
        m = re.search(r"^\W*(?:компания|company)\W*[:：]\s*(.+)$", text, re.I | re.M)
        company = company or (m.group(1).strip()[:60] if m else "") or _company_sentence("\n".join(lines[first:]))
    end = more if more is not None else len(lines)
    main_links = [x for x in links if x[2] < end] or links
    job = make(title, "\n".join(lines[:end]), main_links, company)
    contact = re.search(r"t\.me/|@\w{4,}", " ".join(u for _, u, _ in post["links"]) + text)
    job.is_article = not links and not (contact and HIRING.search(text))
    out = [job]
    for n in (x for x in sorted(titled) if more is not None and x > more):   # "other vacancies at this company"
        role, _ = split_title(lines[n], slash)
        out.append(make(role, f"{role}\nAlso open at {company}", [("", titled[n], n)], company, "", notes=("from-digest",)))
    return out


def _company_sentence(text: str) -> str:
    """'Alpaca is a US-headquartered ...' on the line after the title -> 'Alpaca'."""
    for line in text.split("\n")[1:3]:
        m = re.match(r"\W*(?:в\s+)?([\w*&.' -]{2,50}?)(?:\s*\([^)]*\))?\s+(?:is|was|are|provides|develops|—|–)\s", line)
        if m:
            return m.group(1).strip(" *")
    return ""


# ---------- merging ----------

def merge(jobs: list[Job]) -> list[Job]:
    """Joins jobs that share any key. Keeps the richest text, the earliest dates and all links."""
    by_key: dict[str, int] = {}
    groups: dict[int, list[Job]] = {}
    for i, job in enumerate(jobs):
        ks = keys(job)
        hits = sorted({by_key[k] for k in ks if k in by_key})
        root = hits[0] if hits else i
        groups.setdefault(root, []).append(job)
        for other in hits[1:]:
            groups[root] += groups.pop(other)
            for k, v in by_key.items():
                if v == other:
                    by_key[k] = root
        for k in ks:
            by_key[k] = root
    return [_combine(g) for g in groups.values()]


def _combine(group: list[Job]) -> Job:
    if len(group) == 1:
        group[0].sources = group[0].sources or [group[0].source]
        return group[0]
    every = sorted({k for j in group for k in keys(j)})
    best = max(group, key=lambda j: (j.ai_ok, len(j.text)))
    best.aliases = every
    known = [j.original for j in group if j.original]
    best.original = min(known) if known else None
    best.posted = min(j.posted for j in group)
    best.links = list(dict.fromkeys([u for j in group for u in [j.url, *j.links]]))
    best.sources = list(dict.fromkeys(s for j in group for s in (j.sources or [j.source])))
    best.company = best.company or next((j.company for j in group if j.company), "")
    best.salary = best.salary or next((j.salary for j in group if j.salary), "")
    # Details from a no-AI site must not travel to Gemini inside another site's job.
    usable = [j for j in group if j.ai_ok or not best.ai_ok]
    # Some sites list one job once per country. Keep the version this candidate can apply to, with its link.
    # The employer knows best, and We Work Remotely's word only counts when nobody else names a place.
    told = [j for j in usable if OWN in j.notes] or [j for j in usable if UNPROVEN not in j.notes and geo.classify_job(j.location, j.countries) != "unclear"] or usable
    where = max(told, key=lambda j: (geo.usefulness(j.location, j.countries), j is best))
    who = [n for n in where.notes if n in (OWN, UNPROVEN)]
    best.notes = [n for n in best.notes if n not in (OWN, UNPROVEN)] + who
    if where is not best and (best not in told or geo.usefulness(where.location, where.countries) > geo.usefulness(best.location, best.countries)):
        best.location, best.countries, best.url = where.location, where.countries, where.url
        best.page_state, best.page_text = where.page_state, where.page_text
    best.is_article = all(j.is_article for j in group)
    if urlsplit(best.url).netloc in ("t.me", "lnkd.in"):
        best.url = next((j.url for j in group if urlsplit(j.url).netloc not in ("t.me", "lnkd.in")), best.url)
    return best
