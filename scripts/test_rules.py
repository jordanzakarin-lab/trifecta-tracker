"""Run with: python3 scripts/test_rules.py"""
import json
import re
import unittest
from pathlib import Path

from fetch_news import sort_story

STATES = json.loads((Path(__file__).resolve().parent.parent / "data/states.json").read_text())


def sections(state, title, summary="", tags="", must=False):
    return sort_story(dict(title=title, summary=summary, tags=tags, url="https://example.com/x"), STATES[state], must)


class Rules(unittest.TestCase):
    def test_sections(self):
        for want, state, title in [
            ("healthcare", "CT", "Appeals court upholds Connecticut's school vaccine requirement"),
            ("economy", "MN", "Minnesota lawmakers see improved budget outlook"),
            ("ai", "CO", "Colorado lawmakers lay out plan for data center tax incentives"),
            ("ai", "NY", "Hochul plans to soften New York anti-deepfake bill"),
            ("ai", "CT", "Connecticut Senate passes AI regulation bill"),
            ("democracy", "NM", "New Mexico certifies Nov. 3 election results"),
            ("workers-rights", "CA", "California's minimum wage is climbing above $17 an hour"),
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


class Bills(unittest.TestCase):
    def test_bills(self):
        bills = json.loads((Path(__file__).resolve().parent.parent / "data/bills.json").read_text())
        self.assertEqual(set(bills), set(STATES))
        issues = {"healthcare", "voting-rights", "affordability", "ai", "social-services", "housing"}
        for state, entry in bills.items():
            self.assertTrue(entry["bills"] or entry["note"], state)
            for b in entry["bills"]:
                self.assertIn(b["issue"], issues, b["title"])
                self.assertRegex(b["date"], r"^2026(-(0[1-9]|1[0-2])(-[0-3]\d)?)?$", b["title"])
                self.assertTrue(re.match("https://", b["url"]) and b["summary"] and b["source"], b["title"])


if __name__ == "__main__":
    unittest.main()
