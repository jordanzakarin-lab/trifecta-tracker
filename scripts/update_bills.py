#!/usr/bin/env python3
"""Add new 2027 bills from LegiScan (see find_bills.py) and update the status of in-progress ones.

Only bills with a "track" list in data/bills.json are checked. Titles and summaries
are never changed. Signed bills move to "completed"; vetoed and dead ones to "stopped".
If a site can't be read, its bills keep the last status we confirmed.
"""
import base64, csv, datetime as dt, html, io, json, os, re, sys, time, urllib.parse, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import find_bills

FILE = Path(__file__).resolve().parent.parent / "data/bills.json"
AGENT = "Mozilla/5.0 (compatible; TrifectaTracker)"
CHAMBER = {"H": "House", "S": "Senate", "A": "Assembly"}

FILED, COMMITTEE, ONE, CONFERENCE, BOTH, DESK = ("Filed for 2027", "In committee", "Passed one chamber", "In conference committee",
                                                 "Passed both chambers", "Awaiting governor")
SENT_BACK, SIGNED, VETOED, DIED = "Sent back by governor", "Signed", "Vetoed", "Died"
RANK = {s: i for i, s in enumerate(["Planned for 2027", FILED, "Awaiting a vote", COMMITTEE, ONE, CONFERENCE, BOTH, DESK, SENT_BACK, DIED, VETOED, SIGNED])}
FINAL = (SIGNED, VETOED, DIED)
SESSION = "2027"

# How the legislatures word each step, checked in this order against every line of a bill's history.
STEPS = [(step, re.compile(p, re.I)) for step, p in [
    (SIGNED, r"approved by (?:the )?governor|signed by (?:the )?governor|governor signed|partially vetoed|^approved p\.l\.|^signed chap|^chapter \d|^chaptered by|assigned pa \d|chapter \d+ of the acts|"
             r"(?:became|becomes) law|veto overrid|notwithstanding the objections"),
    (SENT_BACK, r"conditional veto"),
    (VETOED, r"^vetoed|vetoed by|governor vetoed|absolute veto|pocket veto"),
    (DIED, r"^died|no further action|without further action|indefinitely postponed"),
    (DESK, r"(?:presented|delivered|transmitted) to (?:the )?governor|laid before the governor|passed both houses"),
    (BOTH, r"(?:^|\W)to enrollment|to engrossing and enrolling|ordered enrolled|passed final passage|^(?:speaker|president) signed"),
    (CONFERENCE, r"committee of conference appointed|conference committee (?:request|appointed)|conference requested|(?:first|second) conference|in conference"),
    (ONE, r"passed by the (?:senate|assembly|house)|third reading, passed|read third time\..*passed|passed to be engrossed|^passed (?:senate|assembly|roll call)"),
    (COMMITTEE, r"referred to|reassigned to|reported (?:out of|from|favorably)|from committee|^passed to be"),
]]
SKIP = re.compile(r"(?i)^\(?prefiled|for assignment|rescinded")
# "Substituted by A1715": the bill lives on under another number.
MOVED = re.compile(r"(?i)(?:^substituted by|(?:substituted|as amended|conference.*), see|^see) ([AHS])\.? ?0*(\d+)")
# Bills left over when these sessions close can't move again, but the record doesn't say so.
SESSION_ENDS = {}  # such as "MI:2027": "2028-12-31"


def get(url, method="GET", headers={}):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": AGENT, **headers})
    return urllib.request.urlopen(req, timeout=40)


def read(url):
    return get(url).read().decode("utf-8-sig", "replace")


def lines(page):
    page = re.sub(r"(?is)<(script|style).*?</\1>", "", page)
    page = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?i)</(?:tr|td|p|div|li|h\d)>|<br[^>]*>", "\n", page)))
    return [s for s in (re.sub(r"\s+", " ", x).strip() for x in page.split("\n")) if s]


def us(date):
    m, d, y = map(int, date.split("/"))
    return f"{y + 2000 if y < 100 else y}-{m:02}-{d:02}"


def status(actions, state=""):
    """(status, date) from a bill's history, a list of (date, line) with the oldest first."""
    now, since, passed = FILED, actions[0][0], set()
    for date, text in actions:
        if SKIP.search(text):
            continue
        step = next((s for s, p in STEPS if p.search(text)), None)
        if state == "NY" and step == DIED:  # said of every unfinished bill in January, then it carries on
            continue
        if state == "NY" and step == ONE:  # both houses pass the same text, so two votes finish the job
            passed.add(text.lower())
            step = BOTH if len(passed) > 1 else ONE
        if not step or (now in FINAL and not (now == VETOED and step == SIGNED)):
            continue
        if RANK[step] > RANK[now]:
            now, since = step, date
    return now, since


# Readers: each takes what follows the state in "track" and returns the bill's history, oldest first.
def new_jersey(ref):  # 2026/A5658
    year, bill = ref.split("/")
    return [(us(a["ActionDate"]), a["HistoryAction"].strip()) for a in json.loads(read(f"https://www.njleg.state.nj.us/api/billDetail/billHistory/{bill}/{year}"))]


def massachusetts(ref):  # 194/S3141
    court, bill = ref.split("/")
    return [(a["Date"][:10], a["Action"].strip()) for a in json.loads(read(f"https://malegislature.gov/api/GeneralCourts/{court}/Documents/{bill}/DocumentHistoryActions"))
            if not a["IsStricken"]]


def new_york(ref):  # 2025/A11560
    term, bill = ref.split("/")
    page = lines(read(f"https://assembly.state.ny.us/leg/?bn={bill}&term={term}&Actions=Y"))
    return [(us(d), text) for d, text in zip(page, page[1:]) if re.fullmatch(r"\d\d/\d\d/\d{4}", d)]


def washington(ref):  # 2027-28/5010
    biennium, number = ref.split("/")
    start = int(biennium[:4])
    page = read("https://wslwebservices.leg.wa.gov/LegislationService.asmx/GetLegislativeStatusChangesByBillNumber?"
                + urllib.parse.urlencode(dict(biennium=biennium, billNumber=number, beginDate=f"{start - 1}-11-01", endDate=f"{start + 1}-12-31")))
    return [(d, html.unescape(t)) for t, d in re.findall(r"<HistoryLine>(.*?)</HistoryLine>\s*<ActionDate>(\d{4}-\d\d-\d\d)", page, re.S)]


def nevada(ref):  # 84th2027/13076
    session, key = ref.split("/")
    page = lines(read(f"https://www.leg.state.nv.us/App/NELIS/REL/{session}/Bill/FillSelectedBillTab?selectedTab=Overview&billKey={key}"))
    day = lambda s, f: dt.datetime.strptime(s, f).strftime("%Y-%m-%d")
    out = [(day(page[page.index("Introduction Date") + 1], "%A, %B %d, %Y"), "Introduced")]
    if "Bill History" in page:
        date = None
        for x in page[len(page) - page[::-1].index("Bill History"):]:
            if re.fullmatch(r"[A-Z][a-z]{2} \d\d, \d{4}", x):
                date = day(x, "%b %d, %Y")
            elif date:
                out.append((date, x))
    return out


MI_TURN = [0.0]


def michigan(ref):  # 2025-SB-0934. The site allows one request a second.
    time.sleep(max(0, MI_TURN[0] + 1.1 - time.time()))
    MI_TURN[0] = time.time()
    page, out, date = lines(read(f"https://www.legislature.mi.gov/Bills/Bill?ObjectName={ref}")), [], None
    for x in page[page.index("History"):]:
        if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", x):
            date = us(x)
        elif date and not re.match(r"[HS]J \d+ Pg", x):
            out.append((date, x))
    return out


def virginia(ref, cache={}):  # 20271/SB843
    session, bill = ref.split("/")
    if session not in cache:
        cache[session] = {r["Bill_id"]: r for r in csv.DictReader(io.StringIO(read(f"https://lis.blob.core.windows.net/lisfiles/{session}/BILLS.CSV")))}
    r = cache[session][bill]
    out = [(us(r["Introduction_date"]), "Introduced")]
    last = max((us(r[f"Last_{c}_action_date"]), r[f"Last_{c}_action"]) for c in ("house", "senate") if r[f"Last_{c}_action_date"]) if r["Last_house_action_date"] or r["Last_senate_action_date"] else out[0]
    governor = us(r["Last_governor_action_date"]) if r["Last_governor_action_date"] else last[0]
    yes = lambda k: r[k] == "Y"
    if r["Last_house_committee_id"] or r["Last_senate_committee_id"]:
        out.append((last[0], "Referred to committee"))
    if yes("Passed_house") or yes("Passed_senate"):
        out.append((last[0], "Passed Senate"))
    if r["Last_conference_action"]:
        out.append((us(r["Last_conference_action_date"]), "Conference requested"))
    if yes("Passed"):
        out.append((last[0], "Presented to Governor" if "Governor" in last[1] else "Ordered enrolled"))
    if yes("Approved") or yes("Vetoed"):
        out.append((governor, "Governor signed" if yes("Approved") else "Vetoed by Governor"))
    elif yes("Failed"):
        out.append((last[0], "Died"))
    return out


def delaware(ref):  # 143703, the site's own number for the bill
    page = lines(read(f"https://legis.delaware.gov/BillDetail?legislationId={ref}"))
    introduced = us(page[page.index("Introduced on:") + 1])
    m = re.match(r"(.+?) (\d{1,2}/\d{1,2}/\d\d)$", page[page.index("Status:") + 1])
    now, date = (m[1], us(m[2])) if m else (page[page.index("Status:") + 1], introduced)
    for pattern, says in [(r"signed", "Governor signed"), (r"veto", "Vetoed by Governor"), (r"governor", "Presented to Governor"), (r"defeated|stricken|tabled", "Died"),
                          (r"passed", "Passed Senate"), (r"substitut", None), (r"introduced|pre-?filed", "Introduced"), (r"[A-Z]", "Referred to committee")]:
        if re.search(pattern, now, re.I):
            if not says:
                raise ValueError(f"replaced by a substitute: {now}")
            return [(introduced, "Introduced"), (date, says)]


class Remote(io.RawIOBase):
    """Reads parts of a large file on the web, so we can open one table in California's 130 MB archive."""
    def __init__(self, url):
        self.url, self.at, self.size = url, 0, int(get(url, "HEAD").headers["Content-Length"])

    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.at

    def seek(self, offset, whence=0):
        self.at = (0, self.at, self.size)[whence] + offset
        return self.at

    def readinto(self, buffer):
        end = min(self.at + len(buffer), self.size)
        if self.at >= end:
            return 0
        with get(self.url, headers={"Range": f"bytes={self.at}-{end - 1}"}) as r:
            if r.status != 206:
                raise OSError("server ignored the range")
            data = r.read()
        buffer[:len(data)] = data
        self.at += len(data)
        return len(data)


def california(ref, cache={}):  # 202720280SB4
    if not cache:
        names = [f"pubinfo_{ref[:4]}"] + [f"pubinfo_{d}" for d in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat")]  # the full weekly file, then each day's changes
        for name in names:
            try:
                archive = zipfile.ZipFile(io.BufferedReader(Remote(f"https://downloads.leginfo.legislature.ca.gov/{name}.zip"), 1 << 18))
                table = archive.read("BILL_HISTORY_TBL.dat").decode("utf-8", "replace")
            except KeyError:
                continue  # nothing changed that day
            for row in table.split("\n"):
                f = [x.strip("`") for x in row.split("\t")]
                if len(f) > 6:
                    cache.setdefault(f[0], {})[f[1]] = (f[2][:10], int(f[6]) if f[6].isdigit() else 0, f[3])
    return [(d, t) for d, _, t in sorted(cache[ref].values())]


# Every other state goes through LegiScan (free key, in the LEGISCAN_KEY secret), once a day to stay well inside
# its monthly limit. Track is "2027/SB1001": a year the session covers, then the number.
# LegiScan's own milestones for a bill. Its history text fills in the steps it doesn't mark.
EVENTS = {1: FILED, 2: ONE, 3: BOTH, 4: SIGNED, 5: VETOED, 6: DIED, 7: SIGNED, 8: SIGNED, 9: COMMITTEE, 10: COMMITTEE}
# Here LegiScan marks a bill as law when the legislature passes it, so only the governor's action in the history counts.
# Maine's history leaves that out: move its signed bills by hand.
EARLY = ("ME", "CT")


def legiscan_api(op, **args):
    query = urllib.parse.urlencode({"key": os.environ["LEGISCAN_KEY"], "op": op, **args})
    answer = json.loads(read("https://api.legiscan.com/?" + query))
    if answer.get("status") != "OK":
        raise RuntimeError(f"LegiScan refused {op}")  # its message can repeat the key
    return answer


def bill_key(number):
    """SB00196, SB 196 and North Carolina's S196 are all the same bill."""
    letters, digits = re.match(r"([A-Z]+) ?0*(\d+)", number).groups()
    return re.sub(r"^([HS])B$", r"\1", letters) + digits


LISTS = {}  # (state, year) -> (session, {bill key: LegiScan's one-line record}), read once per run


def master_list(state, year, api, lists):
    if (state, year) not in lists:
        sessions = [s for s in api("getSessionList", state=state)["sessions"] if s["year_start"] <= year <= s["year_end"] and not s["special"]]
        session = max(sessions, key=lambda s: "Extra" not in s.get("session_name", ""))
        bills = api("getMasterList", id=session["session_id"])["masterlist"]
        lists[state, year] = session, {bill_key(b["number"]): b for k, b in bills.items() if k != "session" and re.match(r"[A-Z]+ ?0*\d", b["number"])}
    return lists[state, year]


def legiscan(state, ref, api=legiscan_api, lists=LISTS):
    """(status, date, link) for one bill."""
    year, number = int(ref.split("/")[0]), ref.split("/")[1]
    bill = api("getBill", id=master_list(state, year, api, lists)[1][bill_key(number)]["bill_id"])["bill"]
    history = [(h["date"], h["action"]) for h in bill["history"]]
    now, since = status(history, state) if history else (FILED, bill["status_date"])
    if now in FINAL and state != "CT" and state not in STATES:  # LegiScan's own milestones decide
        now, since = FILED, history[0][0]
    for p in bill["progress"]:
        step = EVENTS.get(int(p["event"]))
        if state in EARLY and step == SIGNED or state in STATES and int(p["event"]) == 4:
            step = BOTH
        if step and now not in FINAL and RANK[step] > RANK[now]:
            now, since = step, p["date"] if p["date"] > "2000" else (history or [(bill["status_date"],)])[-1][0]  # some vetoes come undated
    return now, since, bill.get("state_link") or bill["url"]


def plain(text):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(style|script|head)\b.*?</\1>", " ", text))).split())


def opening(text):
    """The start of a bill's text that says what it does: California's digest from "This bill would",
    otherwise from "AN ACT", without the page header."""
    digest = re.search(r"LEGISLATIVE COUNSEL.S DIGEST", text)
    if digest:
        text = text[digest.end():]
    start = re.search(r"\bThis bill would\b" if digest else r"\bAN ACT\b|\bAn act\b", text)
    return text[start.start() if start else 0:].strip()[:1500]


DETAILS = 2  # raise this when details() changes, so that every bill's are fetched again


def details(row, api=legiscan_api):
    """What a bill does, for writing about it: LegiScan's description and the lead sponsors.
    When the description only repeats the title, or only cites the sections changed ("An act to amend
    Section 1 of..."), the opening of the bill's text is kept instead."""
    bill = api("getBill", id=row["bill_id"])["bill"]
    about = plain(bill.get("description") or "")
    out = dict(bill=bill_key(row["number"]), mark=row.get("change_hash"), version=DETAILS,
               sponsors=[f"{s['name']} ({s['party']})" for s in bill.get("sponsors", []) if int(s.get("sponsor_type_id") or 0) == 1][:3])
    same = lambda s: re.sub(r"\W", "", s).lower()
    useful = about and same(about) != same(bill.get("title") or "")
    if useful and not about.startswith("An act "):
        return out | {"description": about[:1500]}
    texts = [x for x in bill.get("texts", []) if "html" in (x.get("mime") or "")]  # PDFs can't be read here
    if texts:
        doc = api("getBillText", id=max(texts, key=lambda x: (x.get("date") or "", x["doc_id"]))["doc_id"])["text"]["doc"]
        out["text"] = opening(plain(base64.b64decode(doc).decode("utf-8", "replace")))
    elif useful:
        out["description"] = about[:1500]
    return out


def add_details(state, entry, api=legiscan_api):
    """Fill in "details" for bills found on LegiScan, again only when LegiScan's mark on the bill changes."""
    notes = []
    for b in entry["inProgress"]:
        if "auto" not in b or not b.get("track"):
            continue
        row = LISTS[state, int(SESSION)][1].get(bill_key(b["track"][0].split("/")[1]))
        had = b.get("details", {})
        if not row or had.get("version") == DETAILS and had.get("mark") == row.get("change_hash"):
            continue
        try:
            b["details"] = details(row, api)
        except Exception as e:  # tried again the next day
            notes.append(f"  ! {state} {b['bill']} details: {type(e).__name__}")
    return notes


STATES = {
    "CA": (california, "California Legislature", lambda r: f"https://leginfo.legislature.ca.gov/faces/billStatusClient.xhtml?bill_id={r}"),
    "DE": (delaware, "Delaware General Assembly", lambda r: f"https://legis.delaware.gov/BillDetail?legislationId={r}"),
    "MA": (massachusetts, "Massachusetts Legislature", lambda r: f"https://malegislature.gov/Bills/{r}"),
    "MI": (michigan, "Michigan Legislature", lambda r: f"https://www.legislature.mi.gov/Bills/Bill?ObjectName={r}"),
    "NV": (nevada, "Nevada Legislature", lambda r: "https://www.leg.state.nv.us/App/NELIS/REL/{}/Bill/{}/Overview".format(*r.split("/"))),
    "NJ": (new_jersey, "New Jersey Legislature", lambda r: f"https://www.njleg.state.nj.us/bill-search/{r}"),
    "NY": (new_york, "New York Assembly", lambda r: "https://assembly.state.ny.us/leg/?bn={1}&term={0}&Summary=Y&Actions=Y".format(*r.split("/"))),
    "VA": (virginia, "Virginia Legislature", lambda r: f"https://lis.virginia.gov/bill-details/{r}"),
    "WA": (washington, "Washington State Legislature", lambda r: "https://app.leg.wa.gov/billsummary?BillNumber={1}&Year={0}".format(r[:4], r.split("/")[1])),
}


def look_up(state, ref, today):
    """(status, date, ref) for one bill, following it if it was folded into another."""
    if ref.startswith("legiscan:"):
        return legiscan(state, ref.split(":")[1])
    if state not in STATES:
        return legiscan(state, ref)
    past = []
    for _ in range(4):
        past += STATES[state][0](ref)
        moved = MOVED.search(past[-1][1]) if state in ("NJ", "MA", "NY") else None
        if not moved or ref.endswith(f"/{moved[1].upper()}{moved[2]}"):
            break
        ref = f"{ref.split('/')[0]}/{moved[1].upper()}{moved[2]}"
    now, since = status(past, state)
    end = SESSION_ENDS.get(f"{state}:{re.split('[/-]', ref)[0]}")
    if end and today > end and RANK[now] < RANK[DESK]:
        now, since = DIED, end
    return now, since, ref


def combine(found, companions):
    """One status for an entry that covers several bills."""
    if companions:  # versions of one bill: the one furthest along counts
        live = [f for f in found if f[0] not in (DIED, VETOED)] or found
        return max(live, key=lambda f: (RANK[f[0]], f[1]))
    if len({f[0] for f in found}) > 1 and all(f[0] in FINAL for f in found):
        return ("Partly signed", max(f[1] for f in found), found[0][2]) if any(f[0] == SIGNED for f in found) else found[0]
    low = min(RANK[f[0]] for f in found)
    return max((f for f in found if RANK[f[0]] == low), key=lambda f: f[1])


RECENT = 7  # days; an older step we only just learned of isn't news


def note_move(b, now, since, found, today):
    """Remember what changed, before the new status is written: "was", the day we saw it ("moved") and whether it was a step forward."""
    recent = str(since) >= (dt.date.fromisoformat(today) - dt.timedelta(days=RECENT)).isoformat()
    ahead = []
    if len(found) > 1 and not b.get("companions"):  # a package: each bill moves by itself
        names, before = b["bill"].split(", "), {p["bill"]: p["status"] for p in b.get("parts", [])}
        parts = [dict(bill=n, status=f[0], date=str(f[1])) for n, f in zip(names, found)] if len(names) == len(found) else []
        for p in parts:
            old = before.get(p["bill"])
            if str(p["date"]) > today:
                p.update(status=old or FILED, date=today)
            if old and p["status"] not in (DIED, VETOED) and RANK[p["status"]] > RANK[old]:
                ahead.append(p["bill"])
                recent = recent or p["date"] >= (dt.date.fromisoformat(today) - dt.timedelta(days=RECENT)).isoformat()
        b["parts"] = parts
    if now == b["status"] and not ahead:
        return
    for k in ("was", "moved", "forward", "ahead"):
        b.pop(k, None)
    if now != b["status"]:
        b["was"] = b["status"]
    b["moved"] = today if recent else str(since)
    if ahead or now not in (DIED, VETOED) and RANK.get(now, 0) > RANK.get(b["status"], 0):
        b["forward"] = True
    if ahead:
        b["ahead"] = ahead


def update_state(state, entry, today, stories=()):
    notes, keep = [], []
    if os.environ.get("LEGISCAN_KEY") and entry.get("searched") != today:
        try:
            session, bills = master_list(state, int(SESSION), legiscan_api, LISTS)
            notes += find_bills.find(state, entry, bills, session, find_bills.mentioned(stories, state, bill_key), legiscan_api, bill_key)
            entry["searched"] = today
            notes += add_details(state, entry)
        except Exception as e:  # often just that LegiScan hasn't opened the 2027 session yet
            notes.append(f"  ! {state} search: {type(e).__name__}")
    for b in entry["inProgress"]:
        own = state in STATES and "auto" not in b  # read from the legislature's own site
        if not b.get("track") or (not own and b.get("checked") == today):
            keep.append(b)
            continue
        mark = None
        if not own and len(b["track"]) == 1 and (state, int(SESSION)) in LISTS:  # LegiScan's mark changes whenever the bill does
            row = LISTS[state, int(SESSION)][1].get(bill_key(b["track"][0].split("/")[1]))
            mark = row and row.get("change_hash")
            if mark and mark == b.get("mark"):
                b["checked"] = today
                keep.append(b)
                continue
        try:
            found = [look_up(state, r, today) for r in b["track"]]
            now, since, ref = combine(found, b.get("companions"))
        except Exception as e:  # keep what we have; "checked" shows how old it is
            notes.append(f"  ! {state} {b['bill']}: {type(e).__name__}{f': {e}' if own else ''}")
            keep.append(b)
            continue
        if now not in FINAL and RANK.get(now, 99) < RANK.get(b["status"], 0):
            notes.append(f"  ? {state} {b['bill']}: read '{now}', keeping '{b['status']}'")
            now, since = b["status"], b["date"]
        if str(since) > today:  # New York dates early filings to opening day; wait for it to come
            now, since, mark = FILED, min(b["date"], today), None
        if not re.match(r"20\d\d-\d\d-\d\d$", str(since)) or since < "2026":  # LegiScan sometimes leaves a date blank
            since = b["date"]
        if now != b["status"]:
            notes.append(f"  {state} {b['bill']}: {b['status']} -> {now} ({since})")
        if own and len(b["track"]) == 1 and ref != b["track"][0]:
            b["track"], b["bill"] = [ref], re.sub(r"^([A-Z]+)", r"\1 ", ref.split("/")[1])
        note_move(b, now, since, found, today)
        _, name, link = STATES[state] if own else (None, "LegiScan", str)
        b.update(status=now, date=since, official=link(ref), checked=today, **({"mark": mark} if mark else {}))
        if now == SIGNED and since < SESSION:
            continue  # only laws from the 2027 sessions are listed
        if now == SIGNED:
            entry["completed"].insert(0, {k: b[k] for k in ("issue", "title", "bill", "summary", "date", "was", "moved", "forward", "parts", "details") if k in b} | {"source": name, "url": link(ref)})
        elif now == DIED and "auto" in b:
            continue  # most bills die quietly; only the hand-picked ones are worth reporting
        elif now in FINAL:
            entry.setdefault("stopped", []).insert(0, b)
        else:
            keep.append(b)
    entry["inProgress"] = sorted(keep, key=lambda b: -RANK.get(b["status"], 9))
    return notes


def main():
    data, today = json.loads(FILE.read_text()), dt.date.today().isoformat()
    stories = json.loads((FILE.parent / "news.json").read_text())["stories"]
    jobs = [(s, data["states"][s], today, stories) for s in data["states"]]
    with ThreadPoolExecutor(len(jobs)) as pool:
        for notes in pool.map(lambda j: update_state(*j), jobs):
            print("\n".join(notes)) if notes else None
    FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    tracked = [b for s in data["states"].values() for b in s["inProgress"] if b.get("track")]
    print(f"{sum(b.get('checked') == today for b in tracked)} of {len(tracked)} tracked bills confirmed today")


if __name__ == "__main__":
    sys.exit(main())
