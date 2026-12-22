#!/usr/bin/env python3
"""Collect political stories from every outlet in data/states.json into data/news.json.

Standard library only.  Usage:
    python3 scripts/fetch_news.py               # routine update (merges with existing stories)
    python3 scripts/fetch_news.py --backfill 6  # also read older feed pages, for first run
    python3 scripts/fetch_news.py --reclassify  # re-run the rules without the network
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

from categories import CATEGORIES, JUNK, NATIONAL, classify
from officials import acted, by_official, leads, same_subject, weights, words

DATA = Path(__file__).resolve().parent.parent / "data"
UA = "TrifectaTracker/1.0 (RSS reader)"
KEEP_DAYS = 60       # normal window
STRETCH_DAYS = 180   # a thin section may reach back this far...
MIN_SECTION = 6      # ...until it holds this many stories
FLOOR_DAYS = 540     # and further still, so every section has...
FLOOR = 2            # ...at least this many stories
EARLIEST = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)  # never show anything older than this
SEARCH_TOPICS = ("data center", "artificial intelligence", "affordable housing", "homelessness", "medicaid")  # first-run top-up
PER_SECTION = 30  # newest stories kept for each state + section
EXCERPT = 180
US_STATES = ("Alabama Alaska Arizona Arkansas California Colorado Connecticut Delaware Florida Georgia Hawaii Idaho Illinois Indiana Iowa "
             "Kansas Kentucky Louisiana Maine Maryland Massachusetts Michigan Minnesota Mississippi Missouri Montana Nebraska Nevada "
             "New_Hampshire New_Jersey New_Mexico New_York North_Carolina North_Dakota Ohio Oklahoma Oregon Pennsylvania Rhode_Island "
             "South_Carolina South_Dakota Tennessee Texas Utah Vermont Virginia West_Virginia Wisconsin Wyoming").replace("_", "~").split()
STATE_NAMES = re.compile(r"\b(?:" + "|".join(s.replace("~", " ") for s in US_STATES) + r")\b")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/xml, */*"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read(15_000_000)


def allowed(url):
    """Honour robots.txt; a missing file means no restrictions."""
    p = urllib.parse.urlsplit(url)
    rp = urllib.robotparser.RobotFileParser()
    try:
        rp.parse(get(f"{p.scheme}://{p.netloc}/robots.txt").decode("utf-8", "ignore").splitlines())
    except Exception:
        return True
    return rp.can_fetch(UA, url)


def clean(text):
    text = html.unescape(html.unescape(text or ""))
    text = re.sub(r"(?s)<(script|style|figure).*?</\1>|<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s*(?:The post .* appeared first on .*|Continue reading.*|Read more.*|\[(?:…|\.\.\.)\])$", "", text)
    return re.sub(r"\s+([,.;:!?])", r"\1", text)


def when(text):
    text = (text or "").strip()
    try:
        d = parsedate_to_datetime(text)
    except Exception:
        try:
            d = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
    return (d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)).astimezone(dt.timezone.utc)


def parse(raw):
    root = ET.fromstring(raw.strip())
    for el in root.iter():
        if isinstance(el.tag, str):
            el.tag = el.tag.split("}")[-1]
    for it in [e for e in root.iter() if e.tag in ("item", "entry")]:
        f = lambda *names: next((c.text for n in names for c in it.findall(n) if c.text and c.text.strip()), "")
        link = f("link") or next((c.get("href", "") for c in it.findall("link") if c.get("rel", "alternate") == "alternate"), "")
        tags = "; ".join((c.text or c.get("term") or "") for c in it.findall("category"))
        date = when(f("pubDate", "published", "date", "updated"))
        link = link.strip()
        if link.startswith(("https://", "http://")) and date:
            yield dict(title=clean(f("title")), url=re.sub(r"[?&](?:utm_[^&#]*|partner=[^&#]*|emc=[^&#]*).*$", "", link),
                       date=date, summary=clean(f("description", "summary", "content"))[:700], tags=clean(tags),
                       author=clean(f("creator", "author") or next((n.text for a in it.findall("author") for n in a if n.tag == "name" and n.text), "")))


def sort_story(it, st, must):
    """Return the sections a story belongs in, or [] to drop it."""
    title, summary, tags = it["title"], it["summary"], it["tags"]
    if not title or JUNK.search(title):
        return []
    opinion = (re.match(r"(?i)(op-ed|opinion|editorial|letters?|column|commentary|(?:lopez|arellano|barabak|chabria|skelton|shaikin):)(?!\w)", title)
               or re.search(r"(?i)\b(opinion|commentary|editorials?|columnists?)\b", tags) or re.search(r"/(?:opinion|commentary|editorials?|letters)/", it["url"]))
    if re.search(r"(?i)\b(sports|obituaries|sponsored)\b", tags) or re.search(r"/(?:sports|obituaries|entertainment|video|repub)/", it["url"]):
        return []
    # Opinion pieces count only when an official wrote them.
    if opinion and not by_official(it.get("author", ""), title, summary, st["code"]):
        return []
    text = f"{title}. {summary}"
    # City names are ambiguous, so match them case-sensitively.
    local = re.search(r"(?<!\w)(?:" + st["local"] + r")(?!\w)", text)
    if must and not local:
        return []
    if not local and (NATIONAL.search(text) or STATE_NAMES.search(text)):
        return []
    other = set(STATE_NAMES.findall(title)) - {st["name"]}
    if other and not re.search(r"(?<!\w)(?:" + st["local"] + r")(?!\w)", title):
        return []
    if not (opinion or acted(title, summary, st["code"], st["local"])):
        return []
    return classify(title, summary, tags)


def read_source(job):
    code, st, src, pages = job
    out, note = [], None
    if not allowed(src["feed"]):
        return code, src["name"], [], "robots.txt disallows"
    for page in range(1, (pages if src.get("paged") else 1) + 1):
        url = src["feed"] if page == 1 else src["feed"] + f"?paged={page}"
        try:
            items = list(parse(get(url)))
        except Exception as e:
            note = f"{type(e).__name__}: {e}" if page == 1 else None
            break
        out += items
        if not items or min(i["date"] for i in items) < CUTOFF:
            break
        time.sleep(0.4)
    for url in src.get("more", []):
        try:
            if allowed(url):
                out += list(parse(get(url)))
        except Exception as e:
            print(f"  ! {code} {src['name']} extra feed: {e}", file=sys.stderr)
    if src.get("search") and pages > 2:
        for topic in SEARCH_TOPICS:
            url = src["url"] + "?" + urllib.parse.urlencode({"s": f'"{topic}"', "feed": "rss2"})
            try:
                if allowed(url):
                    out += list(parse(get(url)))
            except Exception:
                pass  # optional extra; the main feed already worked
            time.sleep(0.4)
    return code, src["name"], [dict(i, outlet=src["name"]) for i in out], note


def one_per_subject(found, states):
    """Keep one story per subject in each state: the newest whose headline shows the official acting."""
    out = []
    for code, st in states.items():
        mine = [s for s in found if s["state"] == code]
        pairs = [words(s["title"], s["summary"][:240], code, st["name"]) for s in mine]
        idf, groups = weights(pairs), []
        for w, s in zip(pairs, mine):  # newest first
            match = next((g for g in groups if 2 * sum(same_subject(w, x, idf) for x, _ in g) >= len(g)), None)
            match.append((w, s)) if match else groups.append([(w, s)])
        for g in groups:
            best = next((s for _, s in g if g[0][1]["date"] - s["date"] <= dt.timedelta(days=3) and leads(s["title"], code, st["local"])), g[0][1])
            out.append(best)
    return sorted(out, key=lambda s: s["date"], reverse=True)


def key(title):
    return re.sub(r"\W+", "", title.lower())[:80]


def main():
    global CUTOFF
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--backfill", type=int, default=2, metavar="PAGES")
    ap.add_argument("--reclassify", action="store_true")
    args = ap.parse_args()
    now = dt.datetime.now(dt.timezone.utc)
    CUTOFF = now - dt.timedelta(days=KEEP_DAYS)
    stretch = now - dt.timedelta(days=STRETCH_DAYS)
    oldest = max(EARLIEST, now - dt.timedelta(days=FLOOR_DAYS))
    states = json.loads((DATA / "states.json").read_text())
    for code, st in states.items():
        st["code"] = code
    path = DATA / "news.json"
    old = json.loads(path.read_text()) if path.exists() else {"stories": []}

    failed = {}
    pool = {}  # (state, url) -> raw story
    for s in old["stories"]:
        if s["state"] in states:
            pool[s["state"], s["url"]] = dict(s, date=when(s["date"]), tags="", kept=s["cats"])
    if args.reclassify:
        for s in pool.values():
            s["kept"] = None
    else:
        jobs = [(c, st, src, args.backfill) for c, st in states.items() for src in st["sources"]]
        with cf.ThreadPoolExecutor(32) as ex:
            for code, name, items, note in ex.map(read_source, jobs):
                if note:
                    failed.setdefault(code, []).append(name)
                    print(f"  ! {code} {name}: {note}", file=sys.stderr)
                for i in items:
                    pool[code, i["url"]] = dict(i, state=code)
        if len(failed) and sum(map(len, failed.values())) > len(jobs) / 2:
            sys.exit("More than half the feeds failed; leaving news.json unchanged.")

    # The same headline in several states is wire copy, not state news.
    seen_in = {}
    for (code, _), s in pool.items():
        seen_in.setdefault(key(s["title"]), set()).add(code)
    must = {(c, x["name"]): x.get("must") for c, st in states.items() for x in st["sources"]}
    found, titles = [], set()
    for (code, url), s in sorted(pool.items(), key=lambda kv: kv[1]["date"], reverse=True):
        k = key(s["title"])
        if not oldest <= s["date"] <= now + dt.timedelta(hours=2) or len(seen_in[k]) > 1 or (code, k) in titles:
            continue
        cats = s.get("kept") or sort_story(s, states[code], must.get((code, s["outlet"])))
        if cats:
            titles.add((code, k))
            found.append(dict(s, state=code, url=url, cats=cats))
    stories, counts = [], {}
    for s in one_per_subject(found, states):
        code, url = s["state"], s["url"]
        limit = PER_SECTION if s["date"] >= CUTOFF else MIN_SECTION if s["date"] >= stretch else FLOOR
        cats = [c for c in s["cats"] if counts.get((code, c), 0) < limit]
        if not cats:
            continue
        for c in cats:
            counts[code, c] = counts.get((code, c), 0) + 1
        text = s["summary"]
        if len(text) > EXCERPT:
            text = text[:EXCERPT].rsplit(" ", 1)[0].rstrip(",;:—- ") + "…"
        stories.append(dict(state=code, cats=cats, title=s["title"], url=url, outlet=s["outlet"],
                            date=s["date"].strftime("%Y-%m-%dT%H:%M:%SZ"), summary=text))

    updated = old.get("updated") if args.reclassify else now.strftime("%Y-%m-%dT%H:%M:%SZ")
    head = json.dumps({"updated": updated, "failed": failed}, ensure_ascii=False)[:-1]
    path.write_text(head + ', "stories": [\n' + ",\n".join(json.dumps(s, ensure_ascii=False) for s in stories) + "\n]}\n")
    print(f"{len(stories)} stories from {len({s['outlet'] for s in stories})} outlets")
    print("      " + "".join(f"{c[:10]:>12}" for c in CATEGORIES))
    for c in states:
        print(f"  {c}  " + "".join(f"{counts.get((c, k), 0):>12}" for k in CATEGORIES))


if __name__ == "__main__":
    main()
