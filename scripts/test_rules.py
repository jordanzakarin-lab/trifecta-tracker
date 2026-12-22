"""Run with: python3 scripts/test_rules.py"""
import datetime as dt
import json
import re
import unittest
from pathlib import Path

from fetch_news import one_per_subject, sort_story

STATES = json.loads((Path(__file__).resolve().parent.parent / "data/states.json").read_text())
for code, st in STATES.items():
    st["code"] = code


def sections(state, title, summary="", tags="", must=False, author=""):
    return sort_story(dict(title=title, summary=summary, tags=tags, author=author, url="https://example.com/x"), STATES[state], must)


class Rules(unittest.TestCase):
    def test_sections(self):
        for want, state, title in [
            ("healthcare", "CT", "Appeals court upholds Connecticut's school vaccine requirement"),
            ("economy", "MN", "Minnesota lawmakers approve a two-year state budget"),
            ("ai", "CO", "Colorado lawmakers lay out plan for data center tax incentives"),
            ("ai", "NY", "Hochul plans to soften New York anti-deepfake bill"),
            ("ai", "CT", "Connecticut Senate passes AI regulation bill"),
            ("democracy", "NM", "New Mexico certifies Nov. 3 election results"),
            ("workers-rights", "CA", "California lawmakers approve a higher minimum wage"),
        ]:
            self.assertEqual(sections(state, title)[:1], [want], title)

    def test_lookalikes(self):
        self.assertNotIn("workers-rights", sections("WI", "Judge strikes down Wisconsin law on recall signatures"))
        self.assertNotIn("workers-rights", sections("WI", "Wisconsin jail detainees on hunger strike, lawmakers say"))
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

    def test_one_per_subject(self):
        def s(title, summary, day):
            return dict(state="NJ", title=title, summary=summary, date=dt.datetime(2026, 12, day))
        same = [
            s("A diverse coalition backs Sherrill’s decision to join federal scholarship tax credit program", "From activists to lawmakers, the governor's decision drew praise", 3),
            s("Gov. Sherrill opts NJ into Trump-backed tax credit program", "A new federal program extends tax credits to residents who give to nonprofits that issue scholarships", 2),
            s("Sherrill formally announces New Jersey will opt into federal scholarship tax credit program", "Governor will treat participation in Trump-backed initiative as a one-year pilot", 1),
        ]
        others = [s("Newark imposes one-year moratorium on new data centers", "A third of residents now live in towns with restrictions", 3),
                  s("NJ panel votes to double special marijuana tax", "The Cannabis Regulatory Commission voted to raise a fee", 2)]
        kept = [x["title"] for x in one_per_subject(sorted(same + others, key=lambda x: x["date"], reverse=True), {"NJ": STATES["NJ"]})]
        self.assertEqual(len(kept), 3, kept)
        self.assertNotIn(same[0]["title"], kept)


class Bills(unittest.TestCase):
    def test_bills(self):
        bills = json.loads((Path(__file__).resolve().parent.parent / "data/bills.json").read_text())
        self.assertRegex(bills["checked"], r"^\d{4}-\d\d-\d\d$")
        self.assertEqual(set(bills["states"]), set(STATES))
        issues = {"healthcare", "voting-rights", "affordability", "ai", "social-services", "housing"}
        statuses = {"Awaiting governor", "In conference committee", "Passed one chamber", "In committee", "Awaiting a vote", "Filed for 2027", "Planned for 2027"}
        for state, entry in bills["states"].items():
            self.assertTrue(entry["completed"] or entry["note"], state)
            self.assertTrue(entry["inProgress"] or entry["pendingNote"], state)
            for b in entry["inProgress"]:
                self.assertIn(b["status"], statuses, b["title"])
            for b in entry["inProgress"] + entry["completed"]:
                self.assertIn(b["issue"], issues, b["title"])
                self.assertRegex(b["date"], r"^20\d\d(-(0[1-9]|1[0-2])(-[0-3]\d)?)?$", b["title"])
                self.assertGreaterEqual(b["date"], "2026", b["title"])
                self.assertTrue(re.match("https://", b["url"]) and b["summary"] and b["source"], b["title"])


if __name__ == "__main__":
    unittest.main()
