"""Keyword rules that decide which stories count and which section they land in.

Edit the word lists here to tune the site. Patterns are case-insensitive
regular expressions matched on word boundaries.
"""
import re


def rx(*words):
    return re.compile(r"\b(?:" + "|".join(words) + r")\b", re.I)


CATEGORIES = {
    "healthcare": rx(
        r"health ?care", r"health insurance", r"health plans?", r"public health", r"mental health", r"behavioral health",
        r"health (?:department|system|centers?|officials|agency|coverage|costs|premiums|benefits|exchange|clinics?)",
        r"medicaid", r"medicare", r"medi-cal", r"masshealth", r"mainecare", r"badgercare", r"obamacare", r"affordable care act", r"aca",
        r"hospitals?", r"nursing homes?", r"doctors?", r"physicians?", r"patients?", r"clinics?", r"medical (?:debt|care|board|aid)",
        r"abortions?", r"reproductive", r"planned parenthood", r"mifepristone", r"contracepti\w+", r"vaccin\w+", r"measles", r"immuniz\w+",
        r"opioids?", r"fentanyl", r"overdoses?", r"addiction", r"prescription drugs?", r"drug prices?", r"pharmac\w+", r"insulin",
        r"gender-affirming", r"maternal", r"midwi\w+", r"dental", r"hospice", r"medical aid in dying", r"psychiatric"),
    "economy": rx(
        r"econom\w+", r"budgets?", r"deficits?", r"shortfalls?", r"tax(?:es|payers?|ation)?", r"tariffs?", r"inflation", r"affordability",
        r"affordable housing", r"housing", r"rents?", r"rent control", r"renters?", r"evictions?", r"zoning", r"new homes", r"tolls?", r"homebuyers?", r"mortgages?",
        r"cost of living", r"revenues?", r"spending plan", r"jobs report", r"job growth", r"small business\w*", r"business climate",
        r"tourism", r"manufacturing", r"farm(?:ers?|ing)", r"agricultur\w+", r"utility (?:bills?|rates?|costs?)", r"(?:electric|energy|power) (?:bills?|rates?|costs?|prices?)",
        r"property insurance", r"child ?care", r"snap benefits", r"snap", r"food stamps", r"poverty", r"credit rating", r"recession", r"investments?", r"bond (?:measure|sale|bill)"),
    "ai": rx(
        r"(?-i:AI)", r"(?-i:A\.I)", r"artificial intelligence", r"generative ai", r"chat ?bots?", r"chatgpt", r"openai", r"anthropic", r"deep ?fakes?",
        r"machine learning", r"facial recognition", r"algorithmic \w+", r"surveillance pricing",
        r"data[ -]cent(?:er|re)s?", r"hyperscal\w+", r"server farms?", r"stargate"),
    "democracy": rx(
        r"elections? (?:officials?|law|laws|security|integrity|results?|board|commission|administration|clerks?|workers?|deniers?|systems?|rules)",
        r"voting", r"voters?", r"voter (?:id|rolls?|registration)", r"ballots?", r"recounts?", r"turnout", r"gerrymander\w*", r"redistrict\w+", r"congressional maps?",
        r"ranked[- ]choice", r"campaign finance", r"dark money", r"ethics", r"lobby(?:ing|ists?)", r"public records", r"open meetings", r"transparency",
        r"sworn in", r"inaugurat\w+", r"trifecta", r"majority leader", r"(?:house|senate|assembly) speaker", r"speaker of the", r"legislative leaders?", r"committee (?:chairs?|assignments)",
        r"supreme court (?:nomin\w+|race|election|seat|candidates?|vacancy|pick)", r"constitutional amendment", r"civil rights", r"first amendment", r"free speech", r"press freedom", r"national guard", r"corruption", r"bribery",
        r"special election", r"secretary of state", r"term limits", r"filibuster", r"supermajority", r"primary (?:election|race|challenge\w*|ballot|voters?)", r"primaries", r"certif\w+ (?:the )?election", r"immigration enforcement", r"sanctuary", r"ice agents?", r"due process"),
    "workers-rights": rx(
        r"unions?", r"unioni[sz]\w+", r"workers", r"(?<!hunger )strikes?(?! (?:down|fear|law|out|a |deal|force|at|zone|on)\b)", r"on strike", r"picket\w*", r"collective bargaining", r"right[- ]to[- ]work",
        r"minimum wage", r"wages?", r"wage theft", r"overtime", r"paid (?:family|sick|medical)(?: and medical)? leave", r"paid leave", r"sick leave", r"family leave",
        r"labor (?:department|board|law|laws|groups?|leaders?|dispute|contract|council|relations|commissioner|movement|unions?)", r"organized labor", r"afl-cio", r"afscme", r"seiu", r"teamsters?", r"uaw", r"farmworkers?",
        r"layoffs?", r"laid off", r"workplace (?:safety|protections?|rules|injur\w+|deaths?|discrimination|raids?)", r"osha", r"unemployment", r"child labor", r"noncompete\w*", r"gig (?:workers?|economy)", r"apprentice\w*", r"employees", r"workers.? comp\w*", r"act 10", r"warehouse quotas?", r"heat standard", r"pensions?"),
}

# A story has to touch government or public policy to count as political news.
DATA_CENTER = rx(r"data[ -]cent(?:er|re)s?")
POLITICS = rx(
    r"gov\.?", r"governors?", r"governor-elect", r"lawmakers?", r"legislat\w+", r"senators?", r"sen\.", r"rep\.", r"representatives?", r"senate", r"assembly\w*", r"house (?:democrats|republicans|speaker|bill)",
    r"state house", r"statehouse", r"capitol", r"bills?", r"laws?", r"veto\w*", r"attorney general", r"\bag\b", r"courts?", r"judges?", r"justices?", r"lawsuits?", r"sues?", r"su(?:ed|ing)", r"rulings?",
    r"democrats?", r"democratic", r"republicans?", r"gop", r"elections?", r"voters?", r"ballots?", r"campaigns?", r"candidates?", r"policy", r"policies", r"politic\w+", r"regulat\w+", r"commission(?:ers?)?",
    r"agency", r"agencies", r"department of", r"state officials?", r"officials", r"mayors?", r"city council", r"county (?:board|commission\w*|council|supervisors)", r"council\w*", r"moratoriums?", r"restrictions?", r"ordinance", r"zoning",
    r"medicaid", r"budgets?", r"tax(?:es)?", r"unions?", r"strikes?", r"minimum wage", r"government", r"federal", r"funding", r"public utilit\w+", r"trump", r"administration")

# National or world stories are dropped unless they mention the state.
NATIONAL = re.compile(
    r"\b(?:trump\w*|vance|congress\w*|white house|u\.s\.|us (?:senate|house|supreme court|military)|supreme court|pentagon|federal (?:reserve|judge|government)|washington, d\.?c\.?|"
    r"doge|hegseth|nasa|rfk|kennedy|noem|bondi|iran\w*|israel\w*|gaza|ukrain\w*|russia\w*|china|chinese|venezuel\w*|greenland|nato|americans?|america|nation(?:al|wide)?|states)\b", re.I)

# Things that share keywords with a section but are never state political news.
JUNK = re.compile(
    r"\b(?:headlines from|viewpoint|flavor|burrito|obituar\w+|horoscope|recipes?|crossword|quiz|photos of the day|things to do|weather forecast|box score|nfl|nba|mlb|nhl|touchdown|quarterback|coach|playoffs?|bowl game|"
    r"tonight's lottery|lottery numbers|concerts?|movie|album|restaurants?|podcast|newsletter|sponsored|letters? to the editor|gift guide|tax deductions: you win|holiday lights|"
    r"more headlines|headlines from|things to know|weekly download|get involved|morning (?:report|memo|briefing)|open thread|live coverage|happy holidays|santa|christmas|homicide|murder\w*|shooting|stabb\w+|crash|robbery)\b", re.I)


def classify(title, summary, tags):
    """Return up to two section ids, strongest first."""
    scores = {}
    for cat, pattern in CATEGORIES.items():
        t = len({m.lower() for m in pattern.findall(title)})
        g = len({m.lower() for m in pattern.findall(tags)})
        b = len({m.lower() for m in pattern.findall(summary)})
        if t:
            scores[cat] = (3 + t + min(g, 1) + min(b, 2), True)
        elif g and b or (b >= 3 and cat != "ai"):
            scores[cat] = (1 + min(g, 1) + min(b, 3), False)
    if not scores:
        return []
    # A headline about a data center always goes to the AI section first.
    center = bool(DATA_CENTER.search(title))
    order = sorted(scores, key=lambda c: (c == "ai" and center, scores[c][0]), reverse=True)
    best = order[0]
    return [best] + [c for c in order[1:2] if scores[c][1] and scores[c][0] >= 4]
