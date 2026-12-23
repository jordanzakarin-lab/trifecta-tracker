"""Run with: python3 scripts/test_rules.py"""
import datetime as dt
import json
import re
import unittest
from pathlib import Path

import find_bills
from fetch_news import one_per_subject, pick, refusals, sort_story, stop_checking, wire_politics, wire_state, wire_topics
from update_bills import STATES as STATE_READERS, bill_key, combine, legiscan, status, update_state

STATES = json.loads((Path(__file__).resolve().parent.parent / "data/states.json").read_text())
for code, st in STATES.items():
    st["code"] = code


def sections(state, title, summary="", tags="", must=False, author=""):
    return sort_story(dict(title=title, summary=summary, tags=tags, author=author, url="https://example.com/x"), STATES[state], must)


class Rules(unittest.TestCase):
    def test_sections(self):
        for want, state, title in [
            ("healthcare", "CT", "Appeals court upholds Connecticut's school vaccine requirement"),
            ("affordability", "MN", "Minnesota lawmakers approve a two-year state budget"),
            ("tech", "CO", "Colorado lawmakers lay out plan for data center tax incentives"),
            ("tech", "NY", "Hochul plans to soften New York anti-deepfake bill"),
            ("tech", "CT", "Connecticut Senate passes AI regulation bill"),
            ("democracy", "NM", "New Mexico certifies Nov. 3 election results"),
            ("affordability", "CA", "California lawmakers approve a higher minimum wage"),
            ("affordability", "MD", "Maryland regulators reject BGE rate hike"),
            ("affordability", "RI", "Rhode Island transit board restores bus service"),
            ("tech", "CO", "Colorado lawmakers want new rules for driverless cars"),
            ("democracy", "NY", "Lawmaker PACs hack campaign contribution limits"),
            ("democracy", "HI", "Hawaiʻi's Citizens United law partially blocked, though enthusiasm remains"),
            ("democracy", "OR", "Oregon attorney general sues over warrantless ICE arrests"),
            ("housing", "WA", "Seattle City Council moves to slash developer fees to spur apartments"),
            ("housing", "NJ", "New Jersey lawmakers advance bill to limit rent increases"),
        ]:
            self.assertEqual(sections(state, title)[:1], [want], title)

    def test_education_is_not_affordability(self):
        for state, title, summary in [
            ("NJ", "Assembly passes universal free school breakfast bill with bipartisan support", ""),
            ("NY", "Hochul plans to spend billions on universal child care", "The governor would raise taxes to lower costs for families."),
            ("CA", "State budget review committee recommends rejecting Sac City Unified school budget", "California officials"),
            ("NJ", "Gov. Sherrill opts NJ into Trump-backed tax credit program", "Donors to scholarship groups get a federal tax credit; teachers unions object."),
            ("WI", "Wisconsin public school property taxes up again this year", "State lawmakers")]:
            got = sections(state, title, summary) or sort_story(dict(title=title, summary=summary, tags="", url="https://x.org/a"), dict(STATES[state], code=state), None, loose=True)
            self.assertEqual(got[:1], ["education"], title)
            self.assertNotIn("affordability", got, title)
        self.assertEqual(sections("HI", "Gov. Green signs state budget", "The plan includes money for schools."), ["affordability"])
        for state, title in [("CT", "Stamford activates automated speed cameras in school zones"), ("WA", "Edmonds City Council bans kratom sales after local teenager’s death"), ("NM", "New Mexico Superintendent of Insurance to hold public comment period for insurance rates")]:
            self.assertNotIn("education", sections(state, title), title)
        self.assertEqual(sections("CT", "Connecticut lawmakers back a new child tax credit")[:1], ["affordability"])

    def test_lookalikes(self):
        self.assertNotIn("housing", sections("NJ", "New Jersey lawmakers vote to ban jails from housing ICE detainees"))
        self.assertEqual(sections("ME", "White House violated lobbying ban in push for voting bill, watchdog finds"), [])
        self.assertEqual(sections("OR", "Newsom’s homelessness task force clears an encampment"), [])
        self.assertNotIn("tech", sections("HI", "Maui officials approve 300-drone show for New Year’s Eve"))
        self.assertNotIn("democracy", sections("WA", "Seattle official pitches primary care overhaul bill"))

    def test_dropped(self):
        wire = dict(title="Rhode Island among states weighing data center bills", summary="", tags="", url="https://rhodeislandcurrent.com/2026/10/12/repub/x/")
        self.assertEqual(sort_story(wire, STATES["RI"], False), [])  # shared national copy
        self.assertEqual(sections("MA", "Trump signs federal budget bill"), [])
        self.assertEqual(sections("WA", "Boise City Council approves data center moratorium", must=True), [])
        self.assertEqual(sections("NY", "Opinion: To lower housing costs, New York has to build"), [])
        self.assertEqual(sections("CA", "Lopez: Kill the gas tax and charge California drivers"), [])
        self.assertEqual(sections("ME", "Ohio lawmakers pass budget"), [])


    def test_officials_only(self):
        for state, title in [
            ("NJ", "Newark imposes one-year moratorium on new data centers"),
            ("NJ", "NJ panel votes to double special marijuana tax"),
            ("GA", "Georgia delays Medicaid work requirements until mid-2027"),
            ("GA", "Kemp extends gas tax suspension another month"),
            ("CO", "Aurora votes to approve stricter rules for data centers"),
            ("VA", "Judge declines to block Virginia’s constitutional abortion protections from taking effect"),
            ("CT", "Appeals court upholds Connecticut's school vaccine requirement law"),
        ]:
            self.assertTrue(sections(state, title), title)
        for state, title in [
            ("NJ", "NJ residents embrace some vaccines, but not universally, new Rutgers poll shows"),
            ("NJ", "Judge rejects recount bid in Paterson school board race"),
            ("GA", "Google to put $17 billion toward data center in Columbia County"),
            ("WA", "Strom Peterson announces campaign for County Council reelection"),
            ("DE", "Hynson wins low-turnout special election for New Castle County Council seat"),
            ("CA", "New AI safety group launches holiday ads to pressure lawmakers on strengthening guardrails"),
            ("NJ", "Harm reduction workers demand oversight of opioid settlement fund spending"),
            ("NJ", "Andy Kim, fellow Democrats plan multiple healthcare tracks next Congress"),
        ]:
            self.assertEqual(sections(state, title), [], title)

    def test_opinion(self):
        title = "Opinion: New Jersey should cap prescription drug prices"
        self.assertEqual(sections("NJ", title, author="Jane Doe"), [])
        self.assertTrue(sections("NJ", title, author="Gov. Mikie Sherrill"))
        self.assertTrue(sections("NJ", title, summary="Joe Vitale is a state senator from Middlesex County."))
        self.assertEqual(sections("NJ", title, summary="Joe Smith is a former state senator."), [])

    def test_age(self):
        now = dt.datetime(2026, 12, 22)
        def s(days, loose=False, state="NJ"):
            return dict(state=state, cats=["tech"], date=now - dt.timedelta(days=days), loose=loose)
        ages = lambda found: [(now - s["date"]).days for s in pick(found, now)]
        self.assertEqual(ages([s(d / 2) for d in range(1, 13)] + [s(9)]), [int(d / 2) for d in range(1, 13)])  # enough from this week
        self.assertEqual(ages([s(1), s(2, True)] + [s(d / 2) for d in range(16, 28)]), [1, 2] + [int(d / 2) for d in range(16, 24)])  # filled up to ten

    def test_wire(self):
        states = {c: dict(s, code=c) for c, s in STATES.items()}
        it = lambda title, summary="", body="": dict(title=title, summary=summary, body=body)
        roundup = it("Democrats who campaigned on affordability lay out 2027 plans on wages, childcare and housing",
                     "After campaigning on affordability, Democrats who recently gained power in state legislatures and governors’ offices now face the challenge of doing something about it",
                     "<p>Ohio Gov.-elect Amy Acton. In Wisconsin, Democrats lead. Wisconsin lawmakers met. Texas will have split control; Gina Hinojosa won. Missouri and Maine too. West Virginia, West Virginia.</p>")
        self.assertEqual(wire_state(roundup, states), ("WI", True))  # the most mentioned; West Virginia isn't Virginia
        self.assertEqual(wire_topics(roundup)[0], "affordability")
        self.assertEqual(wire_state(it("Ohio Supreme Court upholds state ban", body="Maine, Maine, Oregon, Oregon, Ohio"), states), (None, False))
        self.assertEqual(wire_state(it("Congress passes a farm bill", body="Maine, Maine, Oregon, Oregon, Ohio"), states), (None, False))
        self.assertEqual(wire_state(it("Portland council votes", "The Oregon city acted"), states), ("OR", False))  # not Portland, Maine
        self.assertEqual(wire_state(it("Data in 2 state exchanges exposed", "Illinois and Nevada were hit"), states), ("IL", False))
        pick = "Minnesota Gov.-elect Klobuchar names Democratic US Rep. Kelly Morrison to replace her in the Senate"
        self.assertEqual(wire_politics(it(pick), states["MN"]), ["democracy"])
        self.assertEqual(wire_politics(it("Storms in Texas leave at least 1 dead"), states["TX"]), [])

    def test_one_per_subject(self):
        def s(title, summary, day):
            return dict(state="NJ", cats=["affordability"], title=title, summary=summary, date=dt.datetime(2026, 12, day))
        same = [
            s("A diverse coalition backs Sherrill’s decision to join federal scholarship tax credit program", "From activists to lawmakers, the governor's decision drew praise", 3),
            s("Gov. Sherrill opts NJ into Trump-backed tax credit program", "A new federal program extends tax credits to residents who give to nonprofits that issue scholarships", 2),
            s("Sherrill formally announces New Jersey will opt into federal scholarship tax credit program", "Governor will treat participation in Trump-backed initiative as a one-year pilot", 1),
        ]
        others = [s("Newark imposes one-year moratorium on new data centers", "A third of residents now live in towns with restrictions", 3),
                  s("NJ panel votes to double special marijuana tax", "The Cannabis Regulatory Commission voted to raise a fee", 2)]
        kept = [x["title"] for x in one_per_subject(sorted(same + others, key=lambda x: x["date"], reverse=True), {"NJ": STATES["NJ"]})]
        self.assertEqual(len(kept), 3, kept)
        ruling = [dict(state="HI", cats=["democracy"], title=t, summary=x, date=dt.datetime(2026, 12, d)) for t, x, d in [
            ("Grassroot Institute wins ruling in challenge to Hawaii’s ‘dark money’ law", "The Grassroot Institute of Hawaii won a partial victory in federal court when it received a preliminary injunction that protects it against a new state law aimed at getting “dark…", 22),
            ("Hawaiʻi's Citizens United law partially blocked, though enthusiasm remains", "A Hawaiʻi district judge partially blocked the state's historic law aimed at curbing \"dark money\" spending in political campaigns.", 19)]]
        self.assertEqual(len(one_per_subject(ruling, {"HI": STATES["HI"]})), 1)
        self.assertNotIn(same[0]["title"], kept)
        both = [dict(ruling[0], wire="state"), ruling[1]]
        self.assertEqual([x["title"] for x in one_per_subject(both, {"HI": STATES["HI"]})], [ruling[1]["title"]])  # local outlets before AP


class Bills(unittest.TestCase):
    def test_health_policy(self):
        def sort(state, title, summary):
            return sort_story(dict(title=title, summary=summary, tags="", url="https://x.org/a"), dict(STATES[state], code=state), None, loose=True)
        for state, title, summary in [
            ("CT", "CT canceled $637M in medical debt for over 300,000 residents", "The Office of the Healthcare Advocate also launched a new tool."),
            ("AZ", "Another $140M in medical debt forgiven", "Arizonans will see another $140 million in medical debts erased, Gov. Katie Hobbs said."),
            ("CT", "CT ‘volunteer hub’ aims to help Medicaid recipients keep coverage", "The platform will serve as a statewide resource."),
            ("WI", "Wisconsin Measles Vaccinations Rise as Outbreak Continues", "State officials report 80,040 MMR doses since Aug. 1.")]:
            self.assertEqual(sort(state, title, summary), ["healthcare"], title)
        for state, title, summary in [
            ("CT", "Most Americans favor single-payer health system, poll finds", "A majority of Americans now favor it."),
            ("GA", "Cobb County tavern and steakhouse earns 73 on health inspection", "A Cobb County tavern received a C."),
            ("CT", "Every Baby Born In A CT Hospital To Go Home With New Original Book", "If state officials have their way, every child in Connecticut can read.")]:
            self.assertEqual(sort(state, title, summary), [], title)

    def test_housing_policy(self):
        def sort(state, title, summary=""):
            return sort_story(dict(title=title, summary=summary, tags="", url="https://x.org/a"), dict(STATES[state], code=state), None) or \
                sort_story(dict(title=title, summary=summary, tags="", url="https://x.org/a"), dict(STATES[state], code=state), None, loose=True)
        for state, title, summary in [
            ("CT", "Hartford’s “problem landlord” list calls out 9 property owners", "Hartford officials said the landlords owe almost $6 million in total unpaid taxes."),
            ("CT", "DataHaven survey: Rent and housing insecurity still rising in CT", "Housing insecurity has worsened for many in Connecticut."),
            ("MD", "Jawando announces plan to end homelessness by 2034", "County Executive Will Jawando announced a plan.")]:
            self.assertEqual(sort(state, title, summary)[:1], ["housing"], title)
        for state, title, summary in [
            ("CT", "Man Who Found Family’s Bodies Finalizes Purchase of Burlington Home", ""),
            ("MD", "High interest blamed for historic home sales slide in November", "In a new sign of stress in the housing market, sales dropped."),
            ("MD", "20 people, 6 pets displaced by blaze at Germantown mobile home park", "Montgomery County officials said.")]:
            self.assertEqual(sort(state, title, summary), [], title)

    def test_tech_and_democracy_policy(self):
        def sort(state, title, summary=""):
            it = dict(title=title, summary=summary, tags="", url="https://x.org/a")
            return sort_story(it, dict(STATES[state], code=state), None) or sort_story(it, dict(STATES[state], code=state), None, loose=True)
        for state, cat, title, summary in [
            ("CT", "affordability", "PURA rejects $25 million CT Water Company rate hike", "Connecticut regulators turned it down."),
            ("NV", "affordability", "RTC to raise fares to fund service in Southern Nevada; opponents push for other revenue sources", "The commission voted."),
            ("WI", "tech", "Wisconsin unemployment portal offline; state cites maintenance amid cyberattack report", ""),
            ("PA", "tech", "Judge pauses construction of controversial PAX-1 data center", "A Cumberland County judge ordered a temporary pause."),
            ("MA", "democracy", "Michlewitz announces run for Mass. House Speaker, says he has votes to clinch the role", ""),
            ("MA", "democracy", "On rise to the top, Michlewitz showered campaign cash on colleagues", "Rep. Aaron Michlewitz has the votes to become the next House speaker.")]:
            self.assertEqual(sort(state, title, summary)[:1], [cat], title)
        for state, title, summary in [
            ("WI", "Beloit tip leads to 5 arrests in multi-state Amazon fraud investigation", "Wisconsin police departments helped."),
            ("MA", "Google to allow schools to opt out of its AI features", "Massachusetts school districts may opt out."),
            ("GA", "US Senate clears 5-year farm bill with delay to SNAP funding changes", "Georgia lawmakers had asked for the delay."),
            ("MN", "When do Twin Cities grocery stores close on Christmas Eve 2026?", "Minnesota state law."),
            ("PA", "Mechanicsburg business owners unsure about consequences for proposed minimum wage increase", "Pennsylvania lawmakers may act."),
            ("NM", "New Mexico ranching industry shares priorities for upcoming legislative session", "")]:
            self.assertEqual(sort(state, title, summary), [], title)

    def test_speaker_race_is_one_subject(self):
        day = lambda d: dt.datetime(2026, 12, d)
        found = [dict(state="MA", cats=["democracy"], title=t, summary=x, date=day(d)) for t, x, d in [
            ("What to make of the speaker-apparent", "On The Codcast, reporters discuss House Speaker Ron Mariano's time at the helm and Rep. Aaron Michlewitz.", 21),
            ("There's a speaker-in-waiting — and more waiting on several major bills", "The must-read daily newsletter.", 19),
            ("Mariano to step down as House Speaker after 6 years", "Mariano did not indicate if he will be retiring as a state representative.", 14)]]
        self.assertEqual(len(one_per_subject(found, {"MA": STATES["MA"]})), 1)

    def test_refusals(self):
        no, n = "HTTPError: HTTP Error 403: Forbidden", {}
        for _ in range(3):
            n = refusals(n, [("WA", "A", no), ("WA", "B", "HTTPError: HTTP Error 429: Too Many Requests"), ("WA", "C", None)])
        self.assertEqual(n, {"WA A": 3})
        self.assertEqual(refusals({"WA A": 2}, [("WA", "A", None)]), {})
        self.assertEqual(refusals({"WA A": 2}, [("WA", "A", "TimeoutError: x")]), {"WA A": 2})
        n = refusals({}, [("WA", "B", "robots.txt disallows")])
        st = {"WA": {"sources": [{"name": x, "url": x, "feed": x} for x in "AB"], "also": []}}
        self.assertEqual(stop_checking(st, n), ["WA B"])
        self.assertEqual(([x["name"] for x in st["WA"]["sources"]], st["WA"]["also"]), (["A"], [{"name": "B", "url": "B"}]))

    def test_bills(self):
        bills = json.loads((Path(__file__).resolve().parent.parent / "data/bills.json").read_text())
        self.assertRegex(bills["checked"], r"^\d{4}-\d\d-\d\d$")
        self.assertEqual(set(bills["states"]), set(STATES))
        issues = {"healthcare", "affordability", "education", "tech", "democracy", "housing"}
        statuses = {"Awaiting governor", "In conference committee", "Passed one chamber", "In committee", "Awaiting a vote", "Filed for 2027", "Planned for 2027", "Passed both chambers", "Sent back by governor", "Vetoed", "Died", "Partly signed"}
        for state, entry in bills["states"].items():
            stopped = entry.get("stopped", [])
            for b in entry["inProgress"] + stopped:
                self.assertIn(b["status"], statuses, b["title"])
            for b in entry["inProgress"] + entry["completed"] + stopped:
                self.assertIn(b["issue"], issues, b["title"])
                self.assertRegex(b["date"], r"^20\d\d(-(0[1-9]|1[0-2])(-[0-3]\d)?)?$", b["title"])
                self.assertGreaterEqual(b["date"], "2026", b["title"])
            for b in entry["completed"]:
                self.assertGreaterEqual(b["date"], "2027", b["title"])
                self.assertTrue(re.match("https://", b["url"]) and "summary" in b and b["source"], b["title"])

    def test_status(self):
        def read(state, *lines):
            return status([(f"2026-{i + 1:02}-01", x) for i, x in enumerate(lines)], state)[0]
        self.assertEqual(read("NJ", "Introduced, Referred to Assembly Housing Committee"), "In committee")
        self.assertEqual(read("NJ", "Referred to committee", "Passed by the Assembly (55-20-0)", "Received in the Senate, Referred to Senate Budget Committee"), "Passed one chamber")
        self.assertEqual(read("NJ", "Passed by the Assembly", "Passed Senate (Passed Both Houses)", "Approved P.L.2026, c.12."), "Signed")
        self.assertEqual(read("NY", "PASSED SENATE", "DIED IN ASSEMBLY", "PASSED SENATE", "PASSED ASSEMBLY", "DELIVERED TO GOVERNOR"), "Awaiting governor")
        self.assertEqual(read("NY", "PASSED SENATE", "PASSED ASSEMBLY", "DELIVERED TO GOVERNOR", "VETOED MEMO.12"), "Vetoed")
        self.assertEqual(read("MI", "referred to Committee on Health Policy", "assigned PA 14'26 with immediate effect"), "Signed")
        self.assertEqual(read("NV", "Prefiled. Referred to Committee on Judiciary. To printer."), "Filed for 2027")

    def test_combine(self):
        a, b = ("Passed one chamber", "2026-03-01", "x"), ("In committee", "2026-02-01", "y")
        self.assertEqual(combine([a, b], True)[0], "Passed one chamber")  # two versions of one bill
        self.assertEqual(combine([a, b], False)[0], "In committee")  # two separate bills
        self.assertEqual(combine([("Signed", "2026-03-01", "x"), ("Vetoed", "2026-03-02", "y")], False)[0], "Partly signed")

    def test_legiscan(self):
        def read(actions, events, state="AZ"):
            def api(op, **args):
                return {"getSessionList": {"sessions": [dict(session_id=2, year_start=2027, year_end=2028, special=1), dict(session_id=1, year_start=2027, year_end=2028, special=0)]},
                        "getMasterList": {"masterlist": {"session": {}, "0": dict(number="SB1001", bill_id=9)}} if args.get("id") == 1 else {},
                        "getBill": {"bill": dict(url="https://l", state_link="https://s", status_date="2027-01-01", history=[dict(date=d, action=a) for d, a in actions],
                                                 progress=[dict(date=d, event=e) for d, e in events])}}[op]
            return legiscan(state, "2027/SB1001", api, {})
        first = ("2027-01-10", "Prefiled")
        self.assertEqual(read([first], [("2027-01-10", 1)]), ("Filed for 2027", "2027-01-10", "https://s"))
        self.assertEqual(read([first, ("2027-02-01", "Transmitted to Governor")], [("2027-01-10", 1), ("2027-01-20", 2)])[0], "Awaiting governor")
        self.assertEqual(read([first], [("2027-01-10", 1), ("2027-02-01", 8)])[:2], ("Signed", "2027-02-01"))
        self.assertEqual(read([first], [("2027-02-01", 4)], "ME")[0], "Passed both chambers")
        self.assertEqual(read([first, ("2027-02-09", "Signed by the Governor")], [("2027-02-01", 4)], "CT")[:2], ("Signed", "2027-02-09"))
        self.assertEqual(read([first, ("2027-02-09", "Shall this Bill become law notwithstanding the objections of the Governor?")], [("2027-02-01", 4), ("2027-02-09", 5)], "ME")[0], "Vetoed")

    def test_new_bills(self):
        def bill(i, number, title, status=1, last="Read first time", day="2027-01-20", description=""):
            return bill_key(number), dict(bill_id=i, number=number, title=title, description=description, status=status, status_date=day, last_action=last, last_action_date=day, url=f"https://legiscan.com/{i}")
        bills = dict([
            bill(1, "HB0010", "An act relating to health insurance; coverage of insulin"),  # nothing going for it yet
            bill(2, "SB0020", "AN ACT CONCERNING RESIDENTIAL TENANTS AND LANDLORDS", 2),  # passed a chamber
            bill(3, "HB0021", "An Act Concerning Residential Tenants and Landlords", 2),  # its companion
            bill(4, "HB0030", "Relating to artificial intelligence in hiring"),  # in the news
            bill(5, "HB0040", "Voting rights; establishing a state act"),  # a leader's bill
            bill(6, "HB0050", "Voter registration; mail ballots"),  # a leader only cosponsors it
            bill(7, "HR0060", "Recognizing public health week", 2), bill(8, "HB0070", "Naming the Smith memorial hospital", 2),
            bill(9, "HB0080", "Medicaid; dental coverage", 1, "Reported favorably by committee"), bill(11, "SB0090", "Relating to rental cars", 2),
            bill(12, "HB0100", "Relating to minimum wage", 2), bill(13, "HB0110", "Relating to abortion", 1, "Died in committee")])
        def api(op, **a):
            return {"getSessionPeople": {"sessionpeople": {"people": [dict(people_id=1, first_name="Oscar", last_name="De Los Santos"), dict(people_id=2, first_name="Ann", last_name="Santos")]}},
                    "getSponsoredList": {"sponsoredbills": {"bills": [dict(session_id=7, bill_id=5), dict(session_id=7, bill_id=6), dict(session_id=3, bill_id=1)]}},
                    "getBill": {"bill": {"sponsors": [dict(sponsor_type_id=1 if a.get("id") == 5 else 2, party="D", first_name="Oscar", last_name="De Los Santos")]}}}[op]
        entry = dict(completed=[], inProgress=[dict(issue="affordability", title="Wage", bill="HB 100", summary="", status="Filed for 2027", date="2027-01-01")])
        news = find_bills.mentioned([dict(state="AZ", title="Panel hears H.B. 30 on AI", summary="In 2027, a plan"), dict(state="TX", title="HB 10", summary="")], "AZ", bill_key)
        find_bills.find("AZ", entry, bills, dict(session_id=7, year_start=2027), news, api, bill_key)
        self.assertEqual({(b["bill"], b["issue"]) for b in entry["inProgress"][1:]}, {("HB 21", "housing"), ("HB 30", "tech"), ("HB 40", "democracy"), ("HB 80", "healthcare")} if any(b["bill"] == "HB 21" for b in entry["inProgress"]) else
                         {("SB 20", "housing"), ("HB 30", "tech"), ("HB 40", "democracy"), ("HB 80", "healthcare")})
        self.assertEqual(find_bills.find("AZ", entry, bills, dict(session_id=7, year_start=2027), news, api, bill_key), [])  # nothing twice
        fill = dict(bill(20 + i, f"HB{200 + i}", x) for i, x in enumerate(["Medicaid eligibility", "Data centers; water use", "Relating to consumers", "Eviction records", "Data centers; site plans"]))
        def by(party):
            return lambda op, **a: {"getSessionPeople": {"sessionpeople": {"session": {}}}, "getBill": {"bill": {"sponsors": [dict(sponsor_type_id=1, party=party)]}}}[op]
        few = dict(completed=[], inProgress=[dict(issue="tech", title=str(i), bill=None, summary="", status="Planned for 2027", date="2026-12") for i in range(5)])
        find_bills.find("AZ", few, fill, dict(session_id=7, year_start=2027), set(), by("R"), bill_key)
        self.assertEqual(len(few["inProgress"]), 5)
        find_bills.find("AZ", few, fill, dict(session_id=7, year_start=2027), set(), by("D"), bill_key)
        self.assertEqual([b["bill"] for b in few["inProgress"][5:]], ["HB 200", "HB 203"])  # core issues only, and tech is already full
        old = dict([bill(1, "A1", "Relates to rent increases", 2, day="2026-05-01")])
        self.assertEqual(find_bills.find("NJ", dict(completed=[], inProgress=[]), old, dict(session_id=7, year_start=2026), set(), api, bill_key), [])  # left over from 2026
        for raw, nice in [("AN ACT CONCERNING RESIDENTIAL TENANTS", "Residential tenants"), ("Relating to the regulation of data centers.", "Regulation of data centers"),
                          ("An act to amend the public health law, in relation to prescription drug prices", "Prescription drug prices")]:
            self.assertEqual(find_bills.tidy(raw), nice)

    def test_new_bill_keeps_its_source(self):
        import update_bills as U
        old, U.LISTS = U.LISTS, {("NY", 2027): (dict(year_start=2027), {"A22": dict(number="A00022", bill_id=5, change_hash="x")})}
        calls, before = [], U.legiscan
        U.legiscan = lambda state, ref: calls.append(ref) or ("In committee", "2027-01-09", "https://nysenate.gov/a22")
        try:
            e = dict(completed=[], searched="2027-01-10", inProgress=[dict(issue="tech", title="AI", bill="A 22", summary="", status="Filed for 2027", date="2027-01-05", source="LegiScan", url="https://l", track=["legiscan:2027/A00022"], auto=0)])
            for day in ("2027-01-10", "2027-01-11"):  # the second day nothing has changed, so LegiScan isn't asked again
                update_state("NY", e, day)
                b = e["inProgress"][0]
                self.assertEqual((b["official"], b["status"], b["checked"], len(calls)), ("https://nysenate.gov/a22", "In committee", day, 1))
        finally:
            U.LISTS, U.legiscan = old, before

    def test_details(self):
        import base64, update_bills as U
        row = dict(number="S00020", bill_id=5, change_hash="x")
        old, U.LISTS = U.LISTS, {("NY", 2027): (dict(year_start=2027), {"S20": row})}
        calls, bill = [], dict(title="Relates to assaults.", description="Relates to assaults", sponsors=[dict(name="Ann Lee", party="D", sponsor_type_id=1), dict(name="Bo Day", party="R", sponsor_type_id=2)],
                               texts=[dict(doc_id=1, date="2027-01-01", mime="application/pdf"), dict(doc_id=2, date="2027-01-01", mime="text/html")])
        def api(op, id):
            calls.append((op, id))
            return {"getBill": {"bill": bill}, "getBillText": {"text": {"doc": base64.b64encode(b"<head><title>x</title></head><p>AN ACT to amend&nbsp;the <u>penal law</u></p>").decode()}}}[op]
        try:
            e = dict(inProgress=[dict(bill="S 20", auto=0, track=["legiscan:2027/S00020"]), dict(bill="S 9", track=["2027/S9"]), dict(bill=None)])
            U.add_details("NY", e, api)
            self.assertEqual(e["inProgress"][0]["details"], dict(bill="S20", mark="x", version=U.DETAILS, sponsors=["Ann Lee (D)"], text="AN ACT to amend the penal law"))
            self.assertEqual(calls, [("getBill", 5), ("getBillText", 2)])
            U.add_details("NY", e, api)
            self.assertEqual(len(calls), 2)  # nothing changed, so LegiScan isn't asked again
            row["change_hash"], bill["description"] = "y", "Raises the penalty for assaulting a nurse."
            U.add_details("NY", e, api)
            d = e["inProgress"][0]["details"]
            self.assertEqual((d["description"], "text" in d, len(calls)), ("Raises the penalty for assaulting a nurse.", False, 3))
            row["change_hash"] = "z"
            self.assertTrue(U.add_details("NY", e, lambda *a, **k: {}))  # a failure keeps what we had
            self.assertEqual(e["inProgress"][0]["details"], d)
            self.assertFalse(any("details" in b for b in e["inProgress"][1:]))
            d["version"] = U.DETAILS - 1
            row["change_hash"] = "y"
            U.add_details("NY", e, api)  # saved by an older version of the script, so fetched again
            self.assertEqual(e["inProgress"][0]["details"]["version"], U.DETAILS)
            # California's descriptions only cite sections of law
            bill["description"] = "An act to amend Section 1 of the Water Code, relating to water."
            self.assertNotIn("description", U.details(row, api))
            bill["texts"] = bill["texts"][:1]  # only a PDF: the citation is better than nothing
            self.assertEqual(U.details(row, api)["description"], bill["description"])
        finally:
            U.LISTS = old

    def test_opening(self):
        from update_bills import opening
        self.assertEqual(opening("STATE OF NEW YORK 20 IN SENATE Introduced by Sen. LEE AN ACT to amend the penal law"), "AN ACT to amend the penal law")
        self.assertEqual(opening("An act to amend Section 1. LEGISLATIVE COUNSEL\u2019S DIGEST Existing law sets fees. This bill would end them."), "This bill would end them.")
        self.assertEqual(opening("LEGISLATIVE COUNSEL'S DIGEST AB 1, Water. Other wording."), "AB 1, Water. Other wording.")
        self.assertEqual(opening("Be it enacted"), "Be it enacted")

    def test_status_changes(self):
        old = STATE_READERS["NJ"]
        try:
            day = {}
            STATE_READERS["NJ"] = (lambda ref: day[ref], *old[1:])
            def entry(bill, track, **more):
                return dict(completed=[], inProgress=[dict(issue="tech", title="T", bill=bill, summary="", status="Filed for 2027", date="2027-01-05", source="X", url="https://x", track=track, **more)])
            e = entry("A 1", ["2026/A1"])
            day["2026/A1"] = [("2027-01-20", "Referred to committee")]
            update_state("NJ", e, "2027-01-21")
            b = e["inProgress"][0]
            self.assertEqual((b["was"], b["moved"], b["forward"]), ("Filed for 2027", "2027-01-21", True))
            update_state("NJ", e, "2027-01-25")  # nothing new, so the date stays
            self.assertEqual(e["inProgress"][0]["moved"], "2027-01-21")
            day["2026/A1"] += [("2027-01-26", "Absolute Veto")]
            update_state("NJ", e, "2027-01-26")
            self.assertEqual((e["stopped"][0]["was"], "forward" in e["stopped"][0]), ("In committee", False))
            late = entry("A 1", ["2026/A1"])
            day["2026/A1"] = [("2027-01-06", "Referred to committee")]
            update_state("NJ", late, "2027-03-01")  # an old step is dated when it happened, so it isn't highlighted
            self.assertEqual(late["inProgress"][0]["moved"], "2027-01-06")
            p = entry("A 1, A 2", ["2026/A1", "2026/A2"])
            day.update({"2026/A1": [("2027-01-06", "Introduced")], "2026/A2": [("2027-01-06", "Introduced")]})
            update_state("NJ", p, "2027-01-07")
            self.assertNotIn("moved", p["inProgress"][0])
            day["2026/A2"] = [("2027-01-06", "Introduced"), ("2027-01-10", "Passed by the Assembly (55-20-0)")]
            update_state("NJ", p, "2027-01-10")
            b = p["inProgress"][0]
            self.assertEqual((b["status"], b["ahead"], b["forward"], [x["status"] for x in b["parts"]]), ("Filed for 2027", ["A 2"], True, ["Filed for 2027", "Passed one chamber"]))
        finally:
            STATE_READERS["NJ"] = old

    def test_packages(self):
        def group(*rows):
            bills = {bill_key(n): dict(number=n, title=t) for n, t in rows}
            return find_bills.package("H11", bills, {k: [0, find_bills.topic(b["title"]), b] for k, b in bills.items()})
        self.assertEqual(group(("HB10", "Prescription drug prices; reporting"), ("HB11", "Prescription drug prices; review board"), ("HB12", "Prescription drug prices; rebates"), ("HB14", "Prescription drug prices; penalties")), ["H10", "H11", "H12"])
        self.assertEqual(group(("HB11", "Hospital mergers; review"), ("HB12", "Medicaid dental coverage")), ["H11"])

    def test_future_date(self):
        old = STATE_READERS["NJ"]
        try:
            STATE_READERS["NJ"] = (lambda ref: [("2027-01-12", "Referred to committee")], *old[1:])
            e = dict(completed=[], inProgress=[dict(issue="tech", title="T", bill="A 1", summary="", status="Filed for 2027", date="2027-01-12", source="X", url="https://x", track=["2026/A1"])])
            update_state("NJ", e, "2026-12-22")
            self.assertEqual((e["inProgress"][0]["status"], e["inProgress"][0]["date"]), ("Filed for 2027", "2026-12-22"))
        finally:
            STATE_READERS["NJ"] = old

    def test_finished_bills_move(self):
        def entry():
            return dict(completed=[], inProgress=[dict(issue="tech", title="T", bill="A 1", summary="S", status="Awaiting governor", date="2026-12-01", source="X", url="https://x", track=["2026/A1"])])
        old = STATE_READERS["NJ"]
        try:
            for line, home in (("Approved P.L.2026, c.99.", "completed"), ("Absolute Veto", "stopped"), ("Referred to committee", "inProgress")):
                STATE_READERS["NJ"] = (lambda ref, line=line: [("2027-01-20", line)], *old[1:])
                e = entry()
                update_state("NJ", e, "2027-01-22")
                self.assertEqual([k for k in e if e[k]], [home], line)
            self.assertEqual(e["inProgress"][0]["status"], "Awaiting governor")  # never moves backwards
        finally:
            STATE_READERS["NJ"] = old


if __name__ == "__main__":
    unittest.main()
