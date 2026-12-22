#!/usr/bin/env python3
"""Collect political stories from every outlet in data/states.json into data/news.json.

Standard library only.  Usage:
    python3 scripts/fetch_news.py               # routine update (merges with existing stories)
    python3 scripts/fetch_news.py --backfill 6  # read more feed pages, for first run
    python3 scripts/fetch_news.py --reclassify  # re-run the rules without the network
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import html
import json
import os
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
from officials import NAMES, acted, affordability_policy, by_official, democracy_policy, education_policy, health_policy, housing_policy, involved, leads, money, same_subject, tech_policy, weights, words

DATA = Path(__file__).resolve().parent.parent / "data"
UA = "TrifectaTracker/1.0 (RSS reader)"
KEEP_DAYS = 14   # nothing older is ever shown
PREFER_DAYS = 7  # older or looser matches only fill a section up to...
FILL_TO = 5      # ...this many stories
PER_SECTION = 30  # newest stories kept for each state + section
EXCERPT = 180
REFUSALS = 3      # updates in a row an outlet may refuse before we stop checking it
US_STATES = ("Alabama Alaska Arizona Arkansas California Colorado Connecticut Delaware Florida Georgia Hawaii Idaho Illinois Indiana Iowa "
             "Kansas Kentucky Louisiana Maine Maryland Massachusetts Michigan Minnesota Mississippi Missouri Montana Nebraska Nevada "
             "New_Hampshire New_Jersey New_Mexico New_York North_Carolina North_Dakota Ohio Oklahoma Oregon Pennsylvania Rhode_Island "
             "South_Carolina South_Dakota Tennessee Texas Utah Vermont Virginia West_Virginia Wisconsin Wyoming").replace("_", "~").split()
GOVERNORS = re.compile(r"\b(?:Newsom|Becerra|Hochul|Pritzker|Whitmer|Healey|Shapiro|Spanberger|Sherrill|Ayotte|DeSantis|Lombardo|Kotek|Polis|Lamont)\b")  # names that point to one state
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
    text = re.sub(r"^.{0,80}Get unlimited access to .*", "", text)  # a paywall notice, not a summary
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


def sort_story(it, st, must, loose=False):
    """Return the sections a story belongs in, or [] to drop it. `loose` is for filling thin sections."""
    it["title"] = it["title"].lstrip("🔒 ")  # some outlets mark subscriber stories
    title, summary, tags = it["title"], it["summary"], it["tags"]
    if not title or title.startswith("🔊") or JUNK.search(title):
        return []
    opinion = (re.match(r"(?i)(op-ed|opinion|editorial|letters?|column|commentary|(?:lopez|arellano|barabak|chabria|skelton|shaikin):)(?!\w)", title)
               or re.search(r"(?i)\b(opinion|commentary|editorials?|columnists?|viewpoints?|student voice)\b", tags) or re.search(r"/(?:opinion|commentary|editorials?|letters)/", it["url"]))
    if re.search(r"(?i)\b(sports|obituaries|sponsored)\b", tags) or re.search(r"/(?:sports|obituaries|entertainment|video)/", it["url"]):
        return []
    # Reprinted national stories count only when the headline names this state.
    if "/repub/" in it["url"] and not re.search(r"(?<!\w)(?:" + st["local"] + r")(?!\w)", title):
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
    other = set(STATE_NAMES.findall(title)) - {st["name"]} or {g for g in GOVERNORS.findall(title) if g not in NAMES[st["code"]]}
    if other and not re.search(r"(?<!\w)(?:" + st["local"] + r")(?!\w)", title):
        return []
    if not (opinion or money(title, summary, st["code"], st["local"]) or (involved if loose else acted)(title, summary, st["code"], st["local"])):
        for cat, about in (("healthcare", health_policy), ("housing", housing_policy), ("tech", tech_policy), ("democracy", democracy_policy), ("education", education_policy), ("affordability", affordability_policy)):
            if loose and about(title, summary, st["code"], st["local"]) and cat in classify(title, summary, tags):
                return [cat]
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
    return code, src["name"], [dict(i, outlet=src["name"]) for i in out], note


def refusals(before, results):
    """Count refusals in a row for each outlet: {"WA The Seattle Times": 2}.  A robots.txt "no" is final at once."""
    out = {}
    for code, name, note in results:
        k, note = f"{code} {name}", note or ""
        if note.startswith("robots.txt"):
            out[k] = REFUSALS
        elif re.search(r"HTTP Error (?:401|402|403|451)\b", note):
            out[k] = before.get(k, 0) + 1
        elif note and k in before:  # some other trouble says nothing either way
            out[k] = before[k]
    return out


def stop_checking(states, refused):
    """Move outlets that keep refusing from "sources" to the "Read directly" links; return their names."""
    gone = []
    for code, st in states.items():
        for src in [x for x in st["sources"] if refused.get(f"{code} {x['name']}", 0) >= REFUSALS]:
            st["sources"].remove(src)
            st["also"].append({"name": src["name"], "url": src["url"]})
            gone.append(f"{code} {src['name']}")
    return gone


def one_per_subject(found, states):
    """Keep one story per subject in each state: the newest whose headline shows the official acting."""
    out = []
    for code, st in states.items():
        mine = [s for s in found if s["state"] == code]
        pairs = [words(s["title"], s["summary"][:240], code, st["name"]) for s in mine]
        idf, groups = weights(pairs), []
        for w, s in zip(pairs, mine):  # newest first
            match = next((g for g in groups if 2 * sum(same_subject(w, x, idf, bool(set(s["cats"]) & set(y["cats"]))) for x, y in g) >= len(g)), None)
            match.append((w, s)) if match else groups.append([(w, s)])
        for g in groups:
            best = next((s for _, s in g if g[0][1]["date"] - s["date"] <= dt.timedelta(days=3) and leads(s["title"], code, st["local"])), g[0][1])
            out.append(best)
    return sorted(out, key=lambda s: s["date"], reverse=True)


def pick(found, now):
    """This week's solid stories first. Older ones, then looser matches, only fill sections that are still thin."""
    week, counts, kept = now - dt.timedelta(days=PREFER_DAYS), {}, []
    tiers = [[], [], [], []]
    for s in found:
        tiers[2 * s["loose"] + (s["date"] < week)].append(s)
    for tier, limit in zip((tiers[0], tiers[2], tiers[1], tiers[3]), (PER_SECTION, FILL_TO, FILL_TO, FILL_TO)):
        for s in tier:  # newest first
            cats = [c for c in s["cats"] if counts.get((s["state"], c), 0) < limit]
            for c in cats:
                counts[s["state"], c] = counts.get((s["state"], c), 0) + 1
            if cats:
                kept.append(dict(s, cats=cats))
    return sorted(kept, key=lambda s: s["date"], reverse=True)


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
    states = json.loads((DATA / "states.json").read_text())
    for code, st in states.items():
        st["code"] = code
    path = DATA / "news.json"
    old = json.loads(path.read_text()) if path.exists() else {"stories": []}

    failed, results, refused = {}, [], old.get("refused", {})
    pool = {}  # (state, url) -> raw story
    for s in old["stories"]:
        if s["state"] in states:
            pool[s["state"], s["url"]] = dict(s, date=when(s["date"]), tags="", kept=s["cats"] if set(s["cats"]) <= set(CATEGORIES) else None)
    if args.reclassify:
        for s in pool.values():
            s["kept"] = None
    else:
        jobs = [(c, st, src, args.backfill) for c, st in states.items() for src in st["sources"]]
        with cf.ThreadPoolExecutor(32) as ex:
            for code, name, items, note in ex.map(read_source, jobs):
                results.append((code, name, note))
                if note:
                    failed.setdefault(code, []).append(name)
                    print(f"  ! {code} {name}: {note}", file=sys.stderr)
                for i in items:
                    pool[code, i["url"]] = dict(i, state=code)
        if len(failed) and sum(map(len, failed.values())) > len(jobs) / 2:
            sys.exit("More than half the feeds failed; leaving news.json unchanged.")
        if os.environ.get("GITHUB_ACTIONS"):  # only the site's own updates count
            refused = refusals(refused, results)
            listing = json.loads((DATA / "states.json").read_text())
            gone = stop_checking(listing, refused)
            if gone:
                (DATA / "states.json").write_text(json.dumps(listing, ensure_ascii=False, indent=1) + "\n")
                print("No longer checking (automated reading refused): " + ", ".join(gone))
                refused = {k: n for k, n in refused.items() if k not in gone}

    # The same headline in several states is wire copy, not state news.
    seen_in = {}
    for (code, _), s in pool.items():
        seen_in.setdefault(key(s["title"]), set()).add(code)
    must = {(c, x["name"]): x.get("must") for c, st in states.items() for x in st["sources"]}
    found, titles = [], set()
    for (code, url), s in sorted(pool.items(), key=lambda kv: kv[1]["date"], reverse=True):
        k = key(s["title"])
        if not CUTOFF <= s["date"] <= now + dt.timedelta(hours=2) or len(seen_in[k]) > 1 or (code, k) in titles:
            continue
        st, m, loose = states[code], must.get((code, s["outlet"])), s.get("loose", False)
        cats = s.get("kept")
        if not cats:
            cats = sort_story(s, st, m)
            if not cats:
                cats, loose = sort_story(s, st, m, loose=True), True
        if cats:
            titles.add((code, k))
            found.append(dict(s, state=code, url=url, cats=cats, loose=loose))
    stories, counts = pick(one_per_subject(found, states), now), {}
    for s in stories:
        for c in s["cats"]:
            counts[s["state"], c] = counts.get((s["state"], c), 0) + 1
    out = []
    for s in stories:
        text = s["summary"]
        if len(text) > EXCERPT:
            text = text[:EXCERPT].rsplit(" ", 1)[0].rstrip(",;:—- ") + "…"
        out.append(dict(state=s["state"], cats=s["cats"], title=s["title"], url=s["url"], outlet=s["outlet"],
                            date=s["date"].strftime("%Y-%m-%dT%H:%M:%SZ"), summary=text, **({"loose": True} if s["loose"] else {})))

    updated = old.get("updated") if args.reclassify else now.strftime("%Y-%m-%dT%H:%M:%SZ")
    head = json.dumps({"updated": updated, "failed": failed, "refused": refused}, ensure_ascii=False)[:-1]
    path.write_text(head + ', "stories": [\n' + ",\n".join(json.dumps(s, ensure_ascii=False) for s in out) + "\n]}\n")
    print(f"{len(stories)} stories from {len({s['outlet'] for s in stories})} outlets")
    print("      " + "".join(f"{c[:10]:>12}" for c in CATEGORIES))
    for c in states:
        print(f"  {c}  " + "".join(f"{counts.get((c, k), 0):>12}" for k in CATEGORIES))


if __name__ == "__main__":
    main()
