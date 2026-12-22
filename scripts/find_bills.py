"""Find new 2027 bills on LegiScan that fit the site's six topics and are worth following.

Legislatures file thousands of bills and most go nowhere, so a bill is added only when it is moving
(out of committee or past a chamber), a legislative leader is its lead sponsor, the governor asked
for it, or an outlet we follow mentions it by number. While a state has fewer than eight bills listed,
newly filed ones on the core issues fill the gap if a member of the majority party leads them; bills with
more going for them take those places later. update_bills.py runs this once a day for each state.
"""
import html
import re

SESSION_START = "2027-01-01"
PREFILING = "2026-07-01"  # nothing done before this belongs to a 2027 session
PACKAGE = 10    # most bills to list together as one package
PER_TOPIC = 3   # bills added automatically for each state and topic
ENOUGH = 2      # points a bill needs to be added; see points()
FILL_TO = 8     # bills in progress to aim for in each state
SPONSOR_CHECKS = 8  # bills a day in each state whose lead sponsor we look up

# Top leaders for the 2027 sessions (MultiState, Dec. 7, 2026, and later local reports). Update when they change.
LEADERS = {
    "AZ": ["Oscar De Los Santos", "Priya Sundareshan"], "CA": ["Robert Rivas", "Monique Limon"], "CO": ["Jennifer Bacon", "James Coleman"],
    "CT": ["Matt Ritter", "Bob Duff"], "DE": ["Melissa Minor-Brown", "Bryan Townsend"], "HI": ["Nadine Nakamura", "Ronald Kouchi"],
    "IL": ["Don Harmon"], "ME": ["Ryan Fecteau", "Mattie Daughtry"], "MD": ["Joseline Pena-Melnyk", "Bill Ferguson"],
    "MA": ["Aaron Michlewitz", "Karen Spilka"], "MI": ["Ranjeev Puri", "Darrin Camilleri"], "MN": ["Zack Stephenson", "Erin Murphy"],
    "NV": ["Elaine Marzola", "Edgar Flores"], "NJ": ["Craig Coughlin", "Nicholas Scutari"], "NM": ["Javier Martinez", "Mimi Stewart"],
    "NY": ["Carl Heastie", "Shelley Mayer"], "OR": ["Ben Bowman", "Rob Wagner"], "PA": ["Joanna McClinton", "Jay Costa"],
    "RI": ["Christopher Blazejewski", "Valarie Lawson"], "VA": ["Don Scott", "Louise Lucas"], "WA": ["Laurie Jinkins", "Bob Hasegawa"],
    "WI": ["Greta Neubauer", "Dianne Hesselbein"], "GA": ["Carolyn Hugley"], "NC": ["Robert Reives", "Todd Johnson"], "TX": ["Senfronia Thompson"],
}


def rx(*words):
    return re.compile(r"\b(?:" + "|".join(words) + r")\b", re.I)


# Narrower than the news word lists: a bill's title says exactly what it is about.
TOPICS = {
    "healthcare": rx(r"health (?:insurance|insurers?|coverage|benefit\w*|plans?|carriers?|care|facilit\w+|services|equity)", r"healthcare", r"(?:public|mental|behavioral|maternal|reproductive) health\w*", r"medicaid", r"medicare", r"medi-cal", r"masshealth",
                     r"hospitals?", r"nursing (?:homes?|facilit\w+)", r"long-term care", r"home care", r"abortions?", r"contracepti\w+", r"vaccin\w+", r"immuniz\w+", r"prescription drugs?", r"drug (?:pric\w+|costs?|affordability)", r"pharmac\w+", r"insulin",
                     r"opioids?", r"overdoses?", r"medical (?:debts?|bills?|aid in dying|records)", r"gender-affirming", r"midwi\w+", r"infectious diseases?", r"cancer"),
    "affordability": rx(r"(?:public )?utilit(?:y|ies)", r"electric(?:ity)?(?! (?:vehicles?|bicycles?|bikes?|scooters?))", r"ratepayers?", r"energy (?:costs?|assistance|affordability|bills?|rates?)", r"minimum wage", r"wages", r"overtime", r"paid (?:family|sick|medical|leave)[\w ]*",
                        r"(?:child|earned income|working families|renters?|property) tax(?: credits?| relief| exemptions?)?", r"property tax\w*", r"income tax\w*", r"sales tax\w*", r"price gouging", r"(?:junk|hidden) fees?", r"consumer protection", r"consumers?(?! privacy| data)", r"affordab\w+(?! (?:health|housing|homes?|rental|dwelling))", r"cost of living",
                        r"snap", r"supplemental nutrition", r"food (?:assistance|insecurity|banks?)", r"public (?:transit|transportation)", r"mass transit", r"(?:auto|automobile|motor vehicle|car) insurance", r"unemployment (?:insurance|benefits|compensation)",
                        r"tariffs?", r"groceries", r"grocery"),
    "education": rx(r"educat\w+", r"schools?", r"school (?:meals?|breakfasts?|lunch\w*|districts?|boards?|funding|vouchers?)", r"teachers?", r"students?", r"tuition", r"student loans?", r"colleges?", r"universit(?:y|ies)", r"scholarships?", r"literacy", r"pre-?kindergarten", r"(?:universal )?preschool", r"early childhood",
                    r"child ?care", r"day ?care", r"foster (?:care|children|youth|parents?)", r"child welfare", r"children", r"minors?(?! league)", r"youth", r"juveniles?"),
    "tech": rx(r"artificial intelligence", r"data cent(?:er|re)s?", r"(?:data|consumer|digital|online) privacy", r"personal data", r"social media", r"chat ?bots?", r"deep ?fakes?", r"synthetic media", r"algorithm\w*", r"automated decision\w*", r"surveillance pricing", r"broadband", r"facial recognition", r"biometric\w*",
               r"license plate readers?", r"age verification", r"app stores?", r"autonomous vehicles?", r"cyber ?security", r"crypto ?currenc\w+", r"digital assets?", r"(?:cell|smart) ?phones?", r"wireless communication devices?", r"data brokers?", r"drones?", r"unmanned aircraft"),
    "democracy": rx(r"voting", r"voters?", r"elections?", r"ballots?", r"redistricting", r"gerrymander\w*", r"campaign (?:financ\w+|contributions?|funds?|spending)", r"political (?:contributions?|spending|committees?|advertis\w+)", r"lobby\w*", r"ethics", r"public records", r"open meetings", r"freedom of information",
                    r"civil rights", r"discriminat\w+", r"immigrants?", r"immigration", r"hate crimes?", r"human rights", r"national popular vote", r"ranked[- ]choice", r"equal rights", r"transgender", r"same-sex", r"marriage equality", r"book bans?", r"police (?:accountability|misconduct)", r"face coverings?", r"federal (?:agents?|law enforcement)"),
    "housing": rx(r"housing", r"landlords?", r"tenants?", r"tenanc\w+", r"rent(?:s|ers?|al)?", r"evict\w*", r"zoning", r"land use", r"mortgages?", r"foreclosures?", r"homeless\w*", r"accessory dwelling\w*", r"(?:manufactured|mobile) homes?", r"home ?(?:buyers?|owners?|ownership)", r"residential (?:propert\w+|development|building)"),
}
JUNK = re.compile(r"(?i)\b(?:commemorat\w*|memoriali[sz]\w*|in memory|congratulat\w*|honoring|recogni[sz]ing|designat\w+ (?:the|a|an|as|\w+ (?:day|week|month))|awareness (?:day|week|month)|special license plates?|specialty (?:license )?plates?|renam\w+|naming|technical (?:corrections?|changes?|amendments?)|"
                  r"nonsubstantive|proclaim\w*|urging congress|conveyance of|state (?:song|bird|dessert|holiday)|revisor|rental (?:cars?|vehicles?|equipment)|vehicle rentals?|sunset (?:review|date)|restorative housing|isolated confinement|electric personal|bicycles?|commending|celebrating the life|criminal history|background checks?|public adjusters?|(?:city|town|village|county|township) of)\b")
KIND = re.compile(r"^(?:[HSA]|[HSA]B|LD|[HS]F|HP|SP|[HSA]JR|[HS]CA|[AS]CA|HD|SD)\d")  # bills and constitutional amendments, not resolutions
GOVERNOR = re.compile(r"(?i)\b(?:by|at|on) (?:the )?(?:request|behalf) (?:of|-) ?(?:the )?(?:office of the )?(?:governor|administration)|governor['’]s (?:bill|budget|proposal|recommend\w+)")
MOVING = re.compile(r"(?i)\breport(?:ed)? (?:out|favorabl\w*|from|with|do pass|and)|\bdo pass|favorabl[ey] report|ought to pass|(?:second|third|2nd|3rd) read(?:ing)?(?! referred)|(?:placed|put) on (?:the )?(?:calendar|consent)|recommended (?:for )?(?:passage|to pass)|passed (?:out of )?committee")
MENTION = re.compile(r"\b([HSA]\.?B\.?|LD|[HS]F|[HSA]JR|[HS]CA)\s?(\d{1,5})\b|\b([HSA])\.?\s?(\d{3,5})\b")


DEAD = re.compile(r"(?i)^left in|\bdied\b|\bfailed\b|withdrawn|stricken|indefinitely|\btabled\b|inexpedient")
CORE = rx(r"medicaid", r"medical debts?", r"health insurance", r"prescription drugs?", r"drug prices?", r"abortions?", r"reproductive health\w*", r"contracepti\w+", r"vaccin\w+", r"hospitals?", r"minimum wage", r"paid (?:family|sick|medical)", r"child ?care",
          r"(?:electric|utility|energy) (?:rates?|bills?|costs?)", r"ratepayers?", r"price gouging", r"junk fees?", r"child tax credits?", r"school meals?", r"snap", r"affordab\w+", r"artificial intelligence", r"data cent(?:er|re)s?", r"social media", r"chat ?bots?", r"surveillance pricing",
          r"(?:data|consumer) privacy", r"license plate readers?", r"facial recognition", r"voting rights", r"voter registration", r"early voting", r"campaign financ\w+", r"redistricting", r"immigration enforcement", r"immigrants?", r"civil rights", r"national popular vote",
          r"rent (?:increases?|stabilization|control|caps?)", r"evictions?", r"affordable housing", r"school funding", r"universal preschool", r"pre-?kindergarten", r"teacher (?:pay|salar\w+|shortage\w*)", r"tuition", r"special education", r"school vouchers?", r"foster care", r"tenants?", r"zoning", r"homeless\w*", r"accessory dwelling\w*", r"housing")


def topic(title, description=""):
    """The topic a bill belongs to, judged by its title and then its description, or None."""
    if JUNK.search(title):
        return None
    for text in (title, description[:400]):
        score = {t: (len({m.lower() for m in p.findall(text)}), -min((m.start() for m in p.finditer(text)), default=0)) for t, p in TOPICS.items()}
        best = max(score, key=score.get)
        if score[best][0] and (text is title or score[best][0] > 1):  # a description has to say it twice
            return best
    return None


def tidy(title, limit=110):
    """A readable headline from a bill's official title."""
    t = re.sub(r"\s+", " ", html.unescape(title)).strip(" .;")
    t = re.sub(r"\s*\(BDR [\w-]+\)\W*$", "", t)
    if t.upper() == t:
        t = t.lower()
    t = re.sub(r"(?i)^(?:a bill to be entitled )?(?:an? (?:act|bill|joint resolution)[,:]? ?)(?:to amend .{0,200}?,? (?:in relation to|so as to|by|relating to) |(?:relating|relative) to |concerning |regarding |in relation to |providing (?=for))?", "", t)
    t = re.sub(r"(?i)^(?:relat(?:ing|es|ed) to|relative to|concerning|regarding|in relation to) (?:the )?", "", t)
    t = re.sub(r"(?i)^(?:proposing|concurring in|to propose) (?:an? )?(?:proposed )?(?:constitutional )?amendments? to (?:.{0,60}?)constitution(?: of .{0,30}?)?,? (?:relating to|concerning|regarding) ", "Constitutional amendment on ", t)
    t = re.sub(r"(?i)^(?:revis\w+|mak\w+ various changes|amend\w+) (?:provisions |the law )?(?:relating to|governing|concerning) (?:the )?", "", t)
    t = re.split(r"(?i); (?=amend|repeal|to amend|and (?:amend|repeal|declar|provid)|provid\w+ (?:for )?(?:an effective|penalt)|declar|prescrib|creating (?:new )?(?:sections?|a new)|adding (?:new )?sections?|making an appropriation)", t)[0]
    t = re.sub(r"^([^:;]{3,60}); ", r"\1: ", t).strip(" .;,")  # "Data centers; site assessments"
    if len(t) > limit:
        t = t[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    t = re.sub(r"\b(ai|snap|medicaid|medicare|dna|lgbtq)\b", lambda m: m[1].capitalize() if m[1].startswith("medic") else m[1].upper(), t)
    return t[:1].upper() + t[1:]


def same(title):
    """Companion bills carry the same title in both chambers."""
    return re.sub(r"\W+", " ", tidy(title, 400).lower()).strip()


FILLER = set("an act relating to concerning the of and for in on by a or certain provisions requirements regarding revising making various changes relative with from under state law laws bill amend amending".split())


def alike(a, b):
    """True when two different titles are mostly about the same thing."""
    a, b = ({w for w in re.findall(r"[a-z]{3,}", tidy(x, 400).lower()) if w not in FILLER} for x in (a, b))
    return len(a & b) >= 2 and len(a & b) >= 0.5 * min(len(a), len(b))


def package(key, bills, ok):
    """The bills filed back to back with this one, on the same subject: [key, ...] in number order."""
    letters, n = re.match(r"([A-Z]+)(\d+)", key).groups()
    out = [key]
    for step in (-1, 1):
        i = int(n) + step
        while (k := f"{letters}{i}") in ok and len(out) < PACKAGE and ok[k][1] == ok[key][1] and alike(bills[k]["title"], bills[key]["title"]) and same(bills[k]["title"]) != same(bills[key]["title"]):
            out.append(k)
            i += step
    return sorted(out, key=lambda k: int(re.sub(r"\D", "", k)))


def mentioned(stories, state, bill_key):
    """Numbers of the bills named in this state's stories."""
    out = set()
    for s in stories:
        if s["state"] == state:
            for a, n, b, m in MENTION.findall(f"{s['title']} {s['summary']}"):
                out.add(bill_key((a or b).replace(".", "") + (n or m)))
    return out


def points(bill, key, news):
    """How much a bill in LegiScan's list has going for it. Leaders are checked separately because that takes more requests."""
    p = {2: 3, 3: 5}.get(int(bill.get("status") or 0), 0) if (bill.get("status_date") or "") >= PREFILING else 0  # Virginia carries over bills that passed a chamber in 2026
    if not p and MOVING.search(bill.get("last_action") or ""):
        p = 2
    if GOVERNOR.search(f"{bill['title']} {bill.get('description') or ''}"):
        p += 3
    return p + (2 if key in news else 0)


def is_leader(state, person):
    """Match "Oscar De Los Santos" however LegiScan splits the name. First names may be shortened."""
    plain = lambda s: re.sub(r"[^a-z ]", "", (s or "").lower().replace("ñ", "n").replace("ó", "o").replace("é", "e").replace("í", "i").replace("-", " "))
    last, first = plain(person.get("last_name")), plain(person.get("first_name"))
    return bool(last and first) and any(plain(n).endswith(" " + last) and plain(n)[0] == first[0] for n in LEADERS.get(state, []))


def lead_sponsor(state, bill):
    """True when a leader is a primary sponsor, not one of many cosponsors."""
    return any(int(s.get("sponsor_type_id") or 0) == 1 and is_leader(state, s) for s in bill.get("sponsors", []))


def majority(bill):
    """True when a Democrat leads the bill: they run at least one chamber in every state here, so these can move."""
    lead = [s for s in bill.get("sponsors", []) if int(s.get("sponsor_type_id") or 0) == 1]
    return bool(lead) and lead[0].get("party") == "D"


def find(state, entry, bills, session, news, api, bill_key):
    """Add the bills worth following to entry["inProgress"]; return notes on what changed."""
    listed = entry["inProgress"] + entry["completed"] + entry.get("stopped", [])
    have = {bill_key(n.replace(" ", "")) for b in listed for n in re.findall(r"[A-Z]{1,4} ?\d+", b.get("bill") or "")}
    titles = {same(b.get("full") or b["title"]) for b in listed}
    ok = {}
    for key, b in bills.items():
        number = b["number"].replace(" ", "")
        if key in have or int(b.get("status") or 0) > 3 or DEAD.search(b.get("last_action") or "") or not KIND.match(number) or same(b["title"]) in titles:
            continue
        if (b.get("last_action_date") or b.get("status_date") or "") < (SESSION_START if session["year_start"] < 2027 else PREFILING):
            continue  # carried over from 2026 and not touched since
        t = topic(b["title"], b.get("description") or "")
        if t:
            ok[key] = [points(b, key, news), t, b]
    if not ok:
        return []
    try:  # what the leaders have signed on to
        people = [p for p in api("getSessionPeople", id=session["session_id"])["sessionpeople"]["people"] if is_leader(state, p)]
        backed = {b["bill_id"] for p in people for b in api("getSponsoredList", id=p["people_id"])["sponsoredbills"]["bills"] if b["session_id"] == session["session_id"]} if people else set()
        maybe = sorted((k for k, (_, _, b) in ok.items() if b["bill_id"] in backed), key=lambda k: ok[k][2].get("last_action_date") or "", reverse=True)
        for k in maybe[:SPONSOR_CHECKS]:
            if lead_sponsor(state, api("getBill", id=ok[k][2]["bill_id"])["bill"]):
                ok[k][0] += 2
    except (KeyError, TypeError, RuntimeError, OSError) as e:
        print(f"  ! {state} leaders: {type(e).__name__} {e if isinstance(e, KeyError) else str()}")
    notes = []

    def add(score, t, b):
        number = re.sub(r"^([A-Z]+)0*", r"\1 ", b["number"].replace(" ", ""))
        title, about = tidy(b["title"]), tidy(b.get("description") or "", 220)
        entry["inProgress"].append(dict(issue=t, title=title, full=b["title"][:400], bill=number, summary="" if about.rstrip("…")[:40].lower() == title.rstrip("…")[:40].lower() or len(about) < 60 or re.search(r"(?i)commencing with|^to (?:add|amend)", about) else about,
                                        status="Filed for 2027", date=next((d for d in (b.get("status_date"), b.get("last_action_date")) if re.match(r"20(?:2[6-9]|[3-9]\d)-(?:0[1-9]|1[0-2])-[0-3]\d$", d or "")), SESSION_START), source="LegiScan", url=b["url"],
                                        track=[f"legiscan:2027/{b['number'].replace(' ', '')}"], auto=score))
        titles.add(same(b["title"]))
        group = package(bill_key(b["number"].replace(" ", "")), bills, ok)
        if len(group) > 1:  # list a package as one entry, under its strongest bill's title
            entry["inProgress"][-1].update(bill=", ".join(re.sub(r"^([A-Z]+)0*", r"\1 ", bills[k]["number"].replace(" ", "")) for k in group), track=[f"legiscan:2027/{bills[k]['number'].replace(' ', '')}" for k in group])
            titles.update(same(bills[k]["title"]) for k in group)
        notes.append(f"  + {state} {entry['inProgress'][-1]['bill']} ({t}, {score}): {title}")

    for score, t, b in sorted(ok.values(), key=lambda x: (x[0], x[2].get("last_action_date") or ""), reverse=True):
        if score < ENOUGH:
            break
        if same(b["title"]) in titles:
            continue
        mine = [x for x in entry["inProgress"] if "auto" in x and x["issue"] == t]
        if len(mine) >= PER_TOPIC:  # make room only for a bill with clearly more going for it
            weakest = min(mine, key=lambda x: x["auto"])
            if weakest["auto"] + 2 > score or weakest["status"] not in ("Filed for 2027", "In committee"):
                continue
            entry["inProgress"].remove(weakest)
            notes.append(f"  - {state} {weakest['bill']}: replaced")
        add(score, t, b)
    # Fill what's left, the topic with the fewest bills first.
    spare = {k: x for k, x in ok.items() if x[0] < ENOUGH and same(x[2]["title"]) not in titles and CORE.search(x[2]["title"])}
    for _ in range(SPONSOR_CHECKS * 2):
        count = {t: sum(b["issue"] == t for b in entry["inProgress"]) for t in TOPICS}
        open_to = {k: x for k, x in spare.items() if count[x[1]] < PER_TOPIC and same(x[2]["title"]) not in titles}
        if len(entry["inProgress"]) >= FILL_TO or not open_to:
            break
        k = min(open_to, key=lambda k: (count[open_to[k][1]], -len(CORE.findall(open_to[k][2]["title"])), int(re.sub(r"\D", "", k))))
        score, t, b = spare.pop(k)
        try:
            if majority(api("getBill", id=b["bill_id"])["bill"]):
                add(score, t, b)
        except (KeyError, RuntimeError, OSError):
            break
    return notes
