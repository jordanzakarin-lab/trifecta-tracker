"""Keyword rules that decide which stories count and which section they land in.

Edit the word lists here to tune the site. Patterns are case-insensitive
regular expressions matched on word boundaries.
"""
import re


def rx(*words):
    return re.compile(r"\b(?:" + "|".join(words) + r")\b", re.I)


MONEY_IN_POLITICS = (
    r"(?:campaign (?:financ\w+|cash|contributions?|donat\w+|fund\w*|spending|money|accounts?)|dark money|super pacs?|pacs?|political action committees?|(?:political|midterm|big|mega|major|corporate) ?-?donors?|"
    r"lobby(?:ing|ists?)|citizens united|public financing|political (?:spending|money|donations?|contributions?)|war chest|big money|independent expenditures?|pay-to-play|(?:identify|disclos\w+) donors)")
CATEGORIES = {
    "healthcare": rx(
        r"health ?care", r"health insurance", r"health plans?", r"public health", r"mental health", r"behavioral health",
        r"health (?:department|system|centers?|officials|agency|coverage|costs|premiums|benefits|exchange|clinics?)",
        r"medicaid", r"medicare", r"medi-cal", r"masshealth", r"mainecare", r"badgercare", r"obamacare", r"affordable care act", r"aca",
        r"hospitals?", r"nursing homes?", r"doctors?", r"physicians?", r"patients?", r"clinics?", r"medical (?:debt|care|board|aid)",
        r"abortions?", r"reproductive", r"planned parenthood", r"mifepristone", r"contracepti\w+", r"vaccin\w+", r"measles", r"immuniz\w+",
        r"opioids?", r"fentanyl", r"overdoses?", r"addiction", r"prescription drugs?", r"drug prices?", r"pharmac\w+", r"insulin",
        r"health insurers?", r"insurers?", r"medical debts?", r"medicines?", r"medications?", r"drug (?:pricing|costs?)", r"drugmakers?", r"340b", r"glp-1s?", r"covid\S*", r"(?<!bird )flu", r"influenza", r"outbreaks?", r"epidemics?", r"diseases?", r"tuberculosis",
        r"hiv\S*", r"cancer", r"dementia", r"alzheimer\S*", r"autism", r"caregivers?", r"long-term care", r"assisted living", r"home care", r"nurses?", r"nursing", r"emergency rooms?", r"ambulances?", r"medical (?:schools?|costs?|coverage|bills?|providers?)", r"university health", r"health inspectors?",
        r"open enrollment", r"work requirements?", r"retiree (?:health\w*|benefits)", r"disability benefits", r"ivf", r"suicide", r"substance (?:use|abuse)", r"naloxone", r"narcan", r"husky", r"tenncare|medi-?caid", r"covered california", r"access health ct", r"nevada health link",
        r"gender-affirming", r"maternal", r"midwi\w+", r"dental", r"hospice", r"medical aid in dying", r"psychiatric"),
    # What things cost families, and the public services that keep those costs down.
    "affordability": rx(
        r"affordab\w+", r"cost of living", r"(?:lower|cut|cutting|reduce|rising|high|higher|soaring|living|family|consumer|household) (?:costs?|prices?)", r"inflation", r"pric(?:es|ing)", r"price (?:goug\w+|hikes?|caps?|fixing)", r"overcharg\w+", r"junk fees?", r"(?:hidden|late|overdraft|service) fees?",
        r"tariffs?", r"grocer(?:y|ies)", r"consumers?", r"consumer protection", r"refunds?", r"rebates?", r"debt (?:relief|collect\w+)", r"payday lend\w+", r"scams?", r"antitrust", r"monopol\w+",
        r"utilit(?:y|ies)", r"(?:electric\w*|energy|power|heating|water|gas|sewer|internet) (?:bills?|rates?|costs?|prices?|assistance|shutoffs?)", r"rate (?:hikes?|increases?|cases?)", r"ratepayers?", r"gas(?:oline)? tax", r"heating (?:oil|aid)", r"public power", r"power grid", r"utility regulators?", r"public (?:utilit\w+|service) commission", r"electricity",
        r"(?:auto|car) insurance", r"insurance (?:rates?|premiums?|costs?)", r"minimum wage", r"wages?", r"overtime", r"paid (?:family |sick |medical )*leave", r"unemployment (?:benefits|insurance)",
        r"tax(?:es|payers?|ation)?", r"budgets?", r"deficits?", r"shortfalls?", r"spending plan", r"tolls?", r"poverty", r"guaranteed income", r"baby bonds?",
        r"snap", r"food (?:stamps|banks?|assistance|aid|insecurity|benefits)", r"hunger", r"wic",
        r"(?:public|mass|rapid) (?:transit|transportation)", r"transit", r"(?:bus|train|rail|subway|ferry) (?:service|fares?|lines?|routes?|riders?|system)", r"fares?", r"ferr(?:y|ies)", r"light rail", r"public (?:libraries|library|parks?|works|goods|services|pools?)", r"librar(?:y|ies)", r"drinking water", r"water (?:systems?|supply|infrastructure)", r"parks department", r"roads?", r"infrastructure"),
    # Schools, colleges, child care and what the state does for children.
    "education": rx(
        r"(?<!regulation and )educat\w+", r"schools?(?! zones?)", r"school ?(?:boards?|districts?|funding|meals?|lunch(?:es)?|breakfasts?|vouchers?|choice|closures?)", r"free (?:meals?|lunch(?:es)?|breakfasts?)", r"superintendents?(?! of insurance)", r"principals", r"classrooms?", r"teachers?", r"teaching", r"students?(?! housing)", r"curriculum", r"literacy", r"graduation", r"kindergart\w+", r"k-12", r"charter schools?", r"city unified", r"unified (?:school|district|budget)", r"homeschool\w*",
        r"colleges?(?! park| station| sports| football)", r"universit(?:y|ies)", r"higher ed", r"tuition", r"scholarships?", r"student (?:loans?|debt)", r"regents", r"(?<!health )campus(?:es)?",
        r"child ?care", r"day ?cares?", r"pre-?k", r"preschools?", r"early childhood", r"head start", r"after-?school", r"summer (?:camps?|meals)", r"kids?(?! cafe)", r"child(?:ren)?(?:[’']s)?(?! tax)", r"youths?", r"teens?", r"teenagers?(?![’']s death)", r"babies", r"infants?", r"foster (?:care|children|kids|youth|parents?|homes?)", r"child (?:welfare|poverty|protective)", r"adoptions?", r"juvenile (?:justice|detention)"),
    # AI and data centers, plus the rest of technology policy.
    "tech": rx(
        r"(?-i:AI)", r"(?-i:A\.I)", r"artificial intelligence", r"generative ai", r"chat ?bots?", r"chatgpt", r"openai", r"anthropic", r"deep ?fakes?",
        r"machine learning", r"facial recognition", r"algorithm\w*", r"surveillance pricing", r"data[ -]cent(?:er|re)s?", r"hyperscal\w+", r"server farms?", r"supercomput\w+", r"stargate",
        r"tech(?:nology|nologies)?", r"big tech", r"social media", r"tiktok", r"instagram", r"snapchat", r"roblox", r"meta platforms", r"google", r"amazon", r"online (?:safety|privacy|platforms?|age)", r"kids online", r"age verification", r"(?:data|digital|consumer|online) privacy", r"data (?:breach\w*|brokers?)",
        r"cyber\w*", r"hack(?:s|ed|ers?|ing)?", r"ransomware", r"broadband", r"internet access", r"high-speed internet", r"crypto\w*", r"bitcoin", r"semiconductors?", r"chip(?:maker|making| plants?| factor\w+)", r"quantum", r"drones?(?!\W+shows?)", r"license[- ]plate (?:readers?|cameras?)", r"flock(?: safety| cameras?)", r"surveillance (?:cameras?|tech\w*)", r"body cameras?", r"unemployment (?:portal|systems?|website)", r"online unemployment",
        r"self-driving", r"driverless", r"autonomous vehicles?", r"robotaxis?", r"waymo", r"robots?", r"cell ?phones?", r"smart ?phones?", r"phone bans?", r"software", r"apps?", r"digital (?:id|equity|services?)", r"startups?"),
    "democracy": rx(
        r"elections? (?:officials?|law|laws|security|integrity|results?|board|commission|administration|clerks?|workers?|deniers?|systems?|rules)",
        r"voting", r"voters?", r"voter (?:id|rolls?|registration)", r"ballots?", r"recounts?", r"turnout", r"gerrymander\w*", r"redistrict\w+", r"congressional maps?",
        r"ranked[- ]choice", r"ethics", MONEY_IN_POLITICS, r"public records", r"open meetings", r"transparency",
        r"sworn in", r"inaugurat\w+", r"trifecta", r"majority leader", r"(?:house|senate|assembly) speaker", r"speaker(?:ship)? (?:race|vote|fight|bid)", r"speaker-(?:in-waiting|apparent|elect)", r"campaign cash", r"internal affairs", r"legislature", r"lawmakers look", r"speaker of the", r"legislative leaders?", r"committee (?:chairs?|assignments)",
        r"supreme court (?:nomin\w+|race|election|seat|candidates?|vacancy|pick)", r"constitutional amendment", r"civil rights", r"first amendment", r"free speech", r"press freedom", r"national guard", r"corruption", r"bribery",
        r"special election", r"secretary of state", r"term limits", r"filibuster", r"supermajority", r"primary (?:election|race|challenge\w*|ballot|voters?)", r"primaries", r"certif\w+ (?:the )?election", r"immigration enforcement", r"sanctuary", r"(?-i:ICE)", r"ice agents?", r"due process",
        r"discriminat\w+", r"segregat\w+", r"racis[mt]", r"racial", r"racially", r"hate crimes?", r"antisemiti\w+", r"islamophobi\w+", r"lgbtq?\S*", r"transgender", r"trans (?:students?|athletes?|people|youth|kids|rights)", r"same-sex", r"marriage equality", r"gay", r"pride flags?",
        r"equal (?:rights|pay|protection)", r"(?:human|disability|immigrants?|tribal|parental|women[’']s|constitutional|workers?[’']?|tenant) rights", r"immigrants?", r"immigration", r"deport\w+", r"detention (?:centers?|facilit\w+)", r"detainees?", r"asylum", r"diversity", r"dei", r"reparations", r"religious (?:freedom|liberty)", r"book bans?", r"banned books",
        r"police (?:oversight|reform|accountability|misconduct)", r"use of force", r"solitary confinement", r"wrongful\w* convict\w+", r"clemency", r"pardons?", r"executions?", r"death penalty", r"tribal sovereignty", r"accessib\w+", r"disabilit(?:y|ies)", r"title ix", r"title vi", r"attorney general.s office sues", r"elections?", r"legislative session", r"special session"),
    "housing": rx(
        r"housing(?! (?:ice|immigra\w+|migrants?|inmates?|detainees?|communit\w+)\b)", r"rents?", r"rental (?:assistance|fees?|registry|units?|homes?|townhomes?|propert\w+)", r"renters?", r"tenants?", r"landlords?", r"evict\w*",
        r"(?<!center )zoning", r"home ?buyers?", r"home ?owners?", r"homeownership", r"home ?build\w+", r"(?:new|starter|affordable|manufactured|mobile|vacant|single-family|modular|tiny) homes?", r"home (?:prices?|sales?|repairs?|insurance)",
        r"mortgages?", r"foreclosures?", r"apartments?", r"accessory dwelling\w*", r"property insurance", r"developer fees", r"homeless\w*", r"unhoused", r"encampments?", r"shelters?", r"short-term rentals?"),
}

DATA_CENTER = rx(r"data[ -]cent(?:er|re)s?")

# National or world stories are dropped unless they mention the state.
NATIONAL = re.compile(
    r"\b(?:trump\w*|vance|congress\w*|white house|u\.s\.|us (?:senate|house|supreme court|military)|supreme court|pentagon|federal (?:reserve|judge|government)|washington, d\.?c\.?|"
    r"doge|hegseth|nasa|rfk|kennedy|noem|bondi|iran\w*|israel\w*|gaza|ukrain\w*|russia\w*|china|chinese|venezuel\w*|greenland|nato|americans?|america|nation(?:al|wide)?|states)\b", re.I)

# Things that share keywords with a section but are never state political news.
JUNK = re.compile(
    r"\b(?:headlines from|viewpoint|ayotte|notice of|icy roads|hour delay|snow day|one-on-one|opens \S+ registration|holiday (?:season|hours|schedule|closures?|closings?)|flavor|burrito|obituar\w+|horoscope|recipes?|crossword|quiz|photos of the day|things to do|weather forecast|box score|nfl|nba|mlb|nhl|touchdown|quarterback|coach|playoffs?|bowl game|"
    r"tonight's lottery|lottery numbers|concerts?|movie|album|restaurants?|podcast|newsletter|sponsored|letters? to the editor|gift guide|tax deductions: you win|holiday lights|"
    r"more headlines|headlines from|things to know|weekly download|get involved|morning (?:report|memo|briefing)|open thread|live coverage|happy holidays|santa|christmas|our secret to|hit-and-run|record music|tourism portal|area students|alleged relationship with|homicide|murder\w*|shooting|stabb\w+|crash|robbery)\b", re.I)


def classify(title, summary, tags):
    """Return up to two section ids, strongest first."""
    scores = {}
    for cat, pattern in CATEGORIES.items():
        t = len({m.lower() for m in pattern.findall(title)})
        g = len({m.lower() for m in pattern.findall(tags)})
        b = len({m.lower() for m in pattern.findall(summary)})
        if t:
            scores[cat] = (3 + t + min(g, 1) + min(b, 2), True)
        elif g and b or (b >= 3 and cat != "tech"):
            scores[cat] = (1 + min(g, 1) + min(b, 3), False)
    # Schools, colleges and child care are Education & Kids, not Affordability, even when the story is about their cost.
    if "education" in scores and not scores["education"][1]:
        del scores["education"]  # a passing mention of schools or children isn't enough
    if "affordability" in scores:
        if "education" in scores:
            del scores["affordability"]
        elif re.search(r"(?i)\btax[- ]credits?\b", title) and re.search(r"(?i)\b(?:scholarships?|vouchers?|private schools?|teachers?)\b", f"{summary} {tags}"):
            del scores["affordability"]
            scores["education"] = (4, True)
    if not scores:
        return []
    # A headline about a data center always goes to the tech section first.
    center = bool(DATA_CENTER.search(title))
    order = sorted(scores, key=lambda c: (c == "tech" and center, scores[c][0]), reverse=True)
    best = order[0]
    return [best] + [c for c in order[1:2] if scores[c][1] and scores[c][0] >= 4]
