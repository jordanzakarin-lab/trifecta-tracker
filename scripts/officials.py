"""Rules for two questions about a story:

  acted(...)         is this about something state or local officials are doing?
  same_subject(...)  are these two stories about the same thing?

Officials means the governor, attorney general and other statewide officers, state
legislators, city and county governments, and government agencies.
"""
import math
import re

from categories import MONEY_IN_POLITICS

# Statewide officials by state, including those elected in November 2026. Update after elections.
NAMES = {
    "AZ": "Hobbs|Mayes|Fontes|Sundareshan", "CA": "Newsom|Becerra|Bonta|Weber|Bass|Lurie|Mahan",
    "CO": "Polis|Weiser|Griswold|Johnston", "CT": "Lamont|Tong|Bysiewicz|Scanlon", "DE": "Meyer|Gov. Meyer|Jennings|Gay",
    "HI": "Gov\\. Green|Josh Green|Green|Blangiardi|Anne Lopez", "IL": "Pritzker|Raoul|Giannoulias|Brandon Johnson|Mayor Johnson",
    "ME": "Mills|Pingree|Frey|Bellows|Carney", "MD": "Moore|Jawando|Anthony Brown|Lierman|Mayor Scott", "MA": "Michlewitz|Mariano|Spilka|Healey|Campbell|Galvin|DiZoglio|Wu",
    "MI": "Whitmer|Nessel|Benson|Gilchrist|Sheffield", "MN": "Walz|Klobuchar|Ellison|Flanagan|Frey", "NV": "Lombardo|Ford|Aguilar",
    "NJ": "Sherrill|Davenport", "NM": "Lujan Grisham|Haaland|Torrez|Toulouse Oliver|Keller", "NY": "Hochul|Letitia James|AG James|Mamdani|DiNapoli",
    "OR": "Kotek|Rayfield|Keith Wilson", "PA": "Shapiro|Sunday|Davis|Parker", "RI": "McKee|Foulkes|Neronha|Smiley",
    "VA": "Spanberger|Hashmi|Jay Jones|AG Jones", "WA": "Ferguson|Upthegrove|Nick Brown|Hobbs|Katie Wilson", "WI": "Evers|Crowley|Kaul|Neubauer|Hesselbein",
    "GA": "Kemp|Bottoms|Raffensperger|Carr|Dickens|Reynolds", "NC": "Stein|Jeff Jackson|Berger|Destin Hall", "TX": "Abbott|Hinojosa|Paxton|Dan Patrick|Hancock",
}

ACTOR = (
    r"(?i:gov\.|governors?|governor-elect|lt\. gov\.|lieutenant governor|attorney general|ag|a\.g\.|secretary of state|treasurer|comptroller|controller|auditors?|"
    r"insurance commissioner|labor commissioner|agriculture commissioner|superintendent|"
    r"lawmakers?|legislators?|legislatures?|legislative \w+|senators?|assembly ?(?:man|woman|member|members)|delegates?|state reps?\.?|state sens?\.?|representatives?|dep|deq|dmv|"
    r"general assembly|state (?:senate|house|assembly)|statehouse|(?:house|senate|assembly) (?:democrats|republicans|gop|dems|speaker|panel|committee|leaders?)|assembly|senate|committee|panel|"
    r"mayors?|city|cities|town|towns|council\w*|commission(?:ers?)?|supervisors|county|counties|board|aldermen|alders|selectmen|"
    r"officials?|leadership|regulators?|agency|agencies|department|dept\.|division|bureau|authority|administration|admin|state police|task force|"
    r"the state|bills?|legislation|law|measure|ordinance|moratorium|budget|resolution|executive order|proposal|settlement)")

DOES = (
    r"(?i:signs?|signed|breaks? ground|vetoe?s?|vetoed|approves?|approved|pass(?:es|ed)?|advances?|advanced|proposes?|proposed|proposing|unveils?|unveiled|announces?|announced|introduces?|introduced|"
    r"files?|filed|sues?|sued|suing|orders?|ordered|launch(?:es|ed)?|bans?|banned|imposes?|imposed|delays?|delayed|extends?|extended|opts?|opted|seeks?|sought|push(?:es|ed|ing)?|"
    r"asks?|asked|urges?|urged|calls? (?:on|for|to)|called (?:on|for)|rejects?|rejected|blocks?|blocked|adopts?|adopted|certif(?:y|ies|ied)|considers?|considered|considering|weighs?|weighed|weighing|"
    r"votes?|voted|investigates?|investigating|charges?|charged|fines?|fined|awards?|awarded|invests?|invested|expands?|expanded|cuts?|cutting|raises?|raised|plans?|planned|planning|eyes?|eyeing|"
    r"wants?|looks? to|looking to|shifts?|requires?|required|suspends?|suspended|confirms?|confirmed|appoints?|appointed|names|named|directs?|directed|issues?|issued|creates?|created|"
    r"settles?|settled|clears?|cleared|halts?|halted|ends|ended|restores?|restored|repeals?|repealed|defends?|demands?|demanded|requests?|requested|challenges?|challenged|"
    r"holds?|held|hear|hears|heard|moves? (?:to|forward|bills?)|sets?|agrees?|agreed|allows?|allowed|doubles?|hikes?|bails?|pitch(?:es|ed)?|examines?|probes?|audits?|releases?|released|"
    r"reaffirms?|vows?|vowed|pledges?|pledged|joins?|joined|withdraws?|begins?|starts?|starting|enacts?|enacted|overrides?|overrode|drops?|dropped|oppos(?:e|es|ed)|backs?|supports?|"
    r"targets?|tackles?|debates?|discuss(?:es)?|reviews?|revives?|reviving|pauses?|paused|lifts?|lifted|tightens?|loosens?|softens?|caps?|limits?|protects?|funds?|spends?|gives?|grants?|granted|"
    r"offers?|recommends?|recommended|outlines?|lays? out|rolls? out|takes?|took|makes?|made|kills?|stalls?|stalled|fails?|failed|heads? to|goes? to|awaits?|notif(?:y|ies)|mails?|sends?|sent|"
    r"scraps?|scrapped|scales? back|rescinds?|enforces?|enforcing|collects?|recovers?|returns?|reverses?|reversed|repays?|pays?|paid|buys?|sells?|opens?|closes?|"
    r"mulls?|mulling|taps?|tapped|picks?|picked|hires?|freez(?:es|ing)|froze|taking|attempting|attempts?|bans?|leads? (?:\\w+ )?(?:lawsuit|suit|coalition|push|effort)|lets?|says? (?:no|yes) to|elects? (?:not )?to|slams?|adds?|adding|puts?|dissolves?|abolish(?:es)?|replaces?|declares?|declared|activates?|deploys?|bars?|barred|prohibits?|restricts?|revokes?|revoked|denies|denied|works? to|working (?:to|on)|tries|try|trying|unanimously)")
SOON = r"(?:will|would|could|to|may)"  # only counts right after the official: "Oregon to ..."

# Races, results, polls, explainers and opinion are about politics, not about governing.
RACE = re.compile(
    r"(?i)\b(?:polls?|polling|surveys?|survey:|candidates?|campaigns?(?! finance| influencer| cash)|campaigning|on the trail|recounts?|runoff|turnout|flipped|midterms?|nominees?|nominate\w*|"
    r"endorse(?:s|d|ments?)|primaries|(?:primary|general|special|mayoral|governor.s|senate|house|council) (?:race|election|primary|challenge)|seat|reelection|re-election|write-in|"
    r"(?:election|race) results|one-vote|provisional ballots?|cast(?:s|ing)? (?:a |their )?(?:votes?|ballots?)|voters (?:reject|approve|pass|back|elect|oust|keep|say|poised|decide|choose|weigh)\w*|defeats?|concedes?|leads? in|"
    r"wins?(?! (?:approval|against|settlement|case|ruling|\$))|won|op-ed|q&a|5 things|five things|what to know|need to know|here.s what|you have questions|explained|explainer|fact ?check|year in review|"
    r"study|economists?|advocates? (?:say|want|push|demand|press|sue|go)|critics|activists|indicted|guilty|sentenced|convicted|obituary|dies|retires|mansion|trampoline|politics news|roundup|takeaways|analysis|profile|remembering|photos|debate history|forum|daily chicagoan|blue wave|big gains|run for|announces? (?:a )?(?:run|bid)|political notes|report:|town hall|test the system|workers union sues?)\b")
FEDERAL = re.compile(r"(?i)\b(?:u\.?s\.? (?:house|senate|sen|rep|senator|representative|attorney)|congress(?:ional|man|woman|member)?s?|delegation|capitol hill|feds|federal (?:judge|court|prosecutors|agents|officials)|dea|epa|fema|doj|gao|usda|social security administration|farm bill|export controls|king bill|ice agents?|cdc|hhs|cms|"
                     r"gallego|schiff|padilla|bennet|hickenlooper|blumenthal|chris murphy|coons|blunt rochester|schatz|hirono|durbin|duckworth|angus king|susan collins|van hollen|alsobrooks|elizabeth warren|markey|slotkin|gary peters|"
                     r"tina smith|cortez masto|jacky rosen|booker|andy kim|heinrich|luj[aá]n(?! grisham)|schumer|gillibrand|wyden|merkley|fetterman|mccormick|jack reed|whitehouse|warner|kaine|cantwell|patty murray|baldwin|ron johnson|ossoff|warnock|"
                     r"tillis|budd|cornyn|ted cruz|gottheimer)\b")
COURT = re.compile(r"(?i)^(?:\w+ ){0,3}(?:judges?|courts?|jury|justices|appeals)\b")
FEDERAL_WHO = re.compile(r"\bU\.?S\.? (?:Sen|Rep|House|Senate)|\bCongress")


# Court rulings count when they decide state law, statewide elections or what officials may do.
RULING = re.compile(r"(?i)\b(?:rul(?:es?|ed|ing)|uphold\w*|upheld|strikes? down|struck down|block(?:s|ed)?|halts?|sides? with|sided with|toss(?:es|ed)|overturn\w*|declin\w+|reject\w*|orders?|lets?|allows?|clears?|"
                    r"dismiss\w*|paus(?:es|ed)|affirms?|revives?|reinstates?|throws? out|decid\w+|invalidat\w+)\b")
AT_STAKE = re.compile(r"(?i)\b(?:law|laws|ban|act|requirements?|mandate|statute|amendment|constitution\w*|redistricting|(?:congressional|legislative|voting) maps?|gerrymander\w*|ballot (?:measure|question|initiative)|"
                      r"voter (?:rolls?|id|data)|mail(?:-in)? (?:ballots?|voting)|medicaid|abortion|executive order|governor|gov\.|attorney general|ag|legislature|lawmakers|state (?:agency|board|officials|police|election board))(?!\w)")
ONE_PLACE = re.compile(r"(?i)\b(?:recounts?|school board|town|township|village|city council|council race|mayoral|bribery|sentenc\w+|lawsuit filed)\b")


# "Charlestown bans data centers": towns too small to be listed in states.json.
LOCAL_BAN = re.compile(r"^(?:[A-Z][\w.'’-]+ ){1,3}(?i:bans?|passes|adopts|imposes|approves|enacts|considers|extends|weighs)\b.{0,40}(?i:data centers?|moratorium|ordinance|zoning)")


def ruling(title, state, local):
    """True for a court decision that matters statewide."""
    who = rf"(?<!\w)(?:{local}|{NAMES.get(state, 'zzz')})(?!\w)|\b[Ss]tate\b"
    return bool(re.search(r"(?i)\b(?:judges?|courts?|justices)\b", title) and RULING.search(title) and AT_STAKE.search(title)
                and re.search(who, title) and not ONE_PLACE.search(title))


OFFICE = (r"(?:governor|lieutenant governor|attorney general|secretary of state|state treasurer|(?:state )?comptroller|state auditor|state senators?|state representatives?|state reps?\.?|state sens?\.?|"
          r"assembly ?(?:man|woman|member)|delegate|mayor|city council\w*|council ?(?:man|woman|member)|alder\w*|county commissioner|county executive|(?:senate|house|assembly) (?:speaker|president|majority leader|minority leader)|"
          r"(?:commissioner|secretary|director|superintendent) of (?:the )?(?:\w+ ){0,4}(?:department|agency|education|health|labor|insurance))")


MONEY = re.compile(rf"(?i)\b{MONEY_IN_POLITICS}\b")


def money(title, summary, state, local):
    """True for state and local money in politics: donors, PACs, lobbying and the rules on them."""
    if not MONEY.search(title) or FEDERAL.search(title) or re.search(r"(?i)white house|trump|lobbyist moves|\bhires?\b|tool helps|^track ", title):
        return False
    where = rf"(?<!\w)(?:{local}|{NAMES.get(state, 'zzz')})(?!\w)|(?i:\b(?:state|lawmakers?|legislat\w+|governor|gov\.|mayor|council|statehouse|capitol|house speaker)\b)"
    return bool(re.search(where, f"{title}. {summary}"))


# Healthcare is wider than what officials did this week: insurance, benefits, disease, Medicaid,
# hospitals, vaccines and drug prices all count when the story is about this state's policy or public health.
HEALTH_TOPIC = re.compile(r"(?i)\b(?:health (?:insurance|insurers?|coverage|plans?|premiums?|costs?|benefits|centers?|system|department|officials|agency|link|exchange|connector)|health ?care|public health|mental health|behavioral health|university health|health inspectors?|medicaid|medicare|masshealth|mainecare|badgercare|husky|medi-cal|"
                          r"insurers?|open enrollment|work (?:requirements?|rules)|medical (?:debts?|bills|schools?|aid)|retiree health\w*|hospitals?|nursing homes?|long-term care|assisted living|home care|caregivers?|psychiatric|clinics?|doctors?|physicians?|nurses?|midwi\w+|maternity|birth(?:ing)? centers?|"
                          r"measles|vaccin\w+|immuniz\w+|mmr|flu|covid\S*|tuberculosis|outbreaks?|diseases?|hiv\S*|cancer|overdose\w*|opioids?|fentanyl|naloxone|addiction|abortions?|reproductive|mifepristone|contracepti\w+|gender-affirming|prescriptions?|drug (?:pric\w+|costs?)|pharmac\w+|drugmakers?|insulin|340b|glp-1s?|autism|dementia)\b")
HEALTH_POLICY = re.compile(r"(?i)\b(?:medicaid|medicare|masshealth|mainecare|badgercare|husky|insurers?|insurance|coverage|premiums?|open enrollment|uninsured|laws?|legislat\w+|lawmakers?|bills?(?! gates)|gov|governor|medical debts?|340b|drug pricing|prisons?|inspectors?|state(?:wide)?(?:['’]s)? (?:officials|program|agency|department|health|law|data|regulators|report|funding|budget|board|project|initiative|\w+ facility)|"
                           r"(?:health|human|public|social|children|insurance|developmental) (?:services|department|commissioner|officials|advocate|authority|agency)|department of|dhs|idph|dph|county health|city health|health district|county officials|regulators?|"
                           r"measles|outbreaks?|vaccinations?|vaccine (?:rates?|requirements?|mandates?|exemptions?)|cases (?:statewide|climb|rise|confirmed)|funding|federal cuts|medicaid cuts|closures?|closing|merger|acquisition|layoffs|shortages?|staffing|reimbursement|report (?:found|finds|shows)|attorney general|lawsuit|ban)\b")
NOT_POLICY = re.compile(r"(?i)\b(?:commentary|opinion|op-ed|poll|gift|donat\w+|awards?|honored|ribbon|grand opening|recipe|steakhouse|tavern|food inspections?|inspection scores?|sentenced|charged|charges|arrest\w*|guilty|killed|killing|shot|crash\w*|died|dies|death of|obituary|transplant|marathon|fundrais\w+|volunteers? of|"
                        r"americans|u\.s\.|us|nation(?:al|wide|['’]s)?|(?:majority of|some|most|more|many|other) states|states (?:look|seek|move|race|weigh)|state medicaid (?:spending|agencies)|(?:trump|rfk|kennedy|vance)\S*|how to|what to (?:know|do)|here.s (?:what|how)|tips|classes|dogs?|cats?|pets?|zoo|animals?|bird flu|flock|deer|cattle|dancing|morning (?:briefing|memo)|daily news|politics news|"
                        r"thank (?:a|the|you)|books?|can you|brings|bird flu|federal legislation|names? new|new (?:ceo|president)|appoints?|joins|podcast|video|photos|home insurance|property insurance|auto insurance|car insurance|crop insurance|challenge of|meet the|q&a|quiz)\b")


def health_policy(title, summary, state, local):
    """True for a story about this state's health coverage, hospitals, disease or drugs, whoever is acting in it."""
    text = f"{title}. {summary}"
    if re.search(r"\(\w+\.? \d+, 20\d\d\)", title):  # a radio show's episode
        return False
    if not HEALTH_TOPIC.search(title) or not HEALTH_POLICY.search(text) or NOT_POLICY.search(title) or FEDERAL.search(title) or RACE.search(title):
        return False
    return bool(re.search(rf"(?<!\w)(?:{local}|{NAMES.get(state, 'zzz')}|{state})(?!\w)", text))


# Housing works the same way: rents, evictions, homelessness and what gets built count when public policy is part of the story.
HOUSING_TOPIC = re.compile(r"(?i)\b(?:housing(?! (?:ice|immigra\w+|migrants?|inmates?|detainees?|market))|rents?|renters?|rental (?:assistance|units?|homes?|townhomes?|registry)|tenants?|landlords?|evict\w*|zoning|homebuyers?|homeownership|homeless\w*|unhoused|encampments?|accessory dwelling\w*|adus?|foreclosures?|mobile home parks?|affordable (?:homes|apartments|units))\b")
HOUSING_POLICY = re.compile(r"(?i)\b(?:laws?|legislat\w+|lawmakers?|bills?|gov|governor|mayor|county executive|council\w*|commission\w*|(?:city|county|town|state|housing|public) (?:officials|leaders|board|funding|funds|program|agency|authority|department|staff|planners?|land)|city of|officials|ordinance|zoning|"
                            r"affordable[- ]housing|(?:public|subsidized|supportive) housing|section 8|vouchers?|tax credits?|eviction (?:filings?|rates?|cases|moratorium)|rent (?:control|stabili[sz]ation|increases?|caps?)|(?:housing|rent) (?:insecurity|crisis|shortage|costs)|homeless(?:ness)? (?:count|rises?|services|plan)|survey|report|data)\b")
NOT_HOUSING = re.compile(r"(?i)\b(?:commentary|opinion|op-ed|sponsored|for sale|lists|sells?|sold|bought|buys|purchase|holidays?|tour|inside|fires?|blaze|police|shot|killed|charged|arrest\w*|sentenced|white house|house (?:passes|passed|floor)|trump\S*|u\.s\.|us|nation(?:al|wide|['’]s)?|americans|states|"
                         r"home sales|office|animals?|pets?|dogs?|how to|what to (?:know|do)|tips|podcast|video|photos|roundup|quiz|awards?|names? new|donat\w+|gifts?|fundrais\w+|museum|dorms?|ai points|financed|jr)\b")


def housing_policy(title, summary, state, local):
    """True for a story about this state's rents, homelessness or housing supply with public policy in it."""
    text = f"{title}. {summary}"
    if not HOUSING_TOPIC.search(title) or not HOUSING_POLICY.search(text) or NOT_HOUSING.search(title) or FEDERAL.search(title) or RACE.search(re.sub(r"(?i)survey", "", title)):
        return False
    return bool(re.search(rf"(?<!\w)(?:{local}|{NAMES.get(state, 'zzz')}|{state})(?!\w)", text))


# Tech and democracy, on the same terms: each needs a topic in the headline and government in the story.
TECH_TOPIC = re.compile(r"(?i)\b(?:data cent(?:er|re)s?|(?-i:AI)|artificial intelligence|cyber ?(?:attacks?|security)|hack(?:ed|ers?|ing)?|ransomware|data breach|social media|broadband|facial recognition|license[- ]plate (?:readers?|cameras?)|flock cameras?|body cameras?|surveillance|digital privacy|deep ?fakes?|chat ?bots?|robotaxis?|driverless|autonomous vehicles?|"
                        r"online (?:unemployment|benefits|voter)|unemployment (?:portal|systems?|website)|cell ?phone bans?|crypto\w*)\b")
TECH_POLICY = re.compile(r"(?i)\b(?:laws?|legislat\w+|lawmakers?|bills?|gov|governor|mayor|council\w*|commission\w*|supervisors|officials|regulators?|ordinance|zoning|moratori\w+|tax (?:breaks?|incentives?|credits?|exemptions?)|judge (?:orders?|ordered|halts?|pauses?)|state (?:systems?|agency|agencies|department|cites|data)|"
                         r"unemployment (?:portal|systems?|claims?|website)|benefits agreements?|sheriff\S*|police departments?|law enforcement agencies|school districts?|public (?:hearing|records)|township|residents (?:are|fear|oppose|organiz\w+)|neighbors)\b")
DEMOCRACY_TOPIC = re.compile(r"(?i)\b(?:(?:house|senate|assembly) (?:speaker|president|majority leader|leadership)|speaker(?:ship)? (?:race|vote|fight|bid)|speaker-(?:in-waiting|apparent|elect)|legislative leaders|lawmakers look to|constitutional officers|foia|voting rights|voter (?:rolls?|registration|id|data)|mail(?:-in)? (?:ballots?|voting)|early voting|redistrict\w+|gerrymander\w*|ballot (?:measures?|questions?|initiatives?)|campaign cash|"
                             r"ethics|public records|open meetings|transparency|civil rights|discriminat\w+|(?-i:ICE)|immigrants?|immigration|deport\w+|detention cent(?:er|re)s?|sanctuary|lgbtq?\S*|transgender|hate crimes?|police (?:reform|oversight|accountability|misconduct)|(?:reforming|reforms?) .{0,40}internal affairs|disability rights)\b")
DEMOCRACY_POLICY = re.compile(r"(?i)\b(?:laws?|legislature|legislat\w+|lawmakers?|statehouse|house speaker|senate president|(?:house|senate|assembly) (?:democrats|republicans|leaders\w*|ways and means)|gov|governor|attorney general|secretary of state|election officials|clerks?|mayor|council\w*|commission\w*|supervisors|sheriff\S*|police departments?|department|"
                              r"city officials|state officials|ordinance|policy|policies|ballot|voters|advocacy groups|courts? ruling)\b")
NOT_POLICY_NEWS = re.compile(r"(?i)\b(?:commentary|opinion|op-ed|sponsored|top (?:5|five|10|ten)|best of|favorite|mistake|how to|what to (?:know|do)|tips|podcast|video:?|photos|quiz|awards?|names? new|donat\w+|gifts?|holidays?|books?|toys?|(?:year|years) in|the year|archives|"
                            r"sentenced|guilty|arrest\w*|charged|shot|killed|killing|murder\w*|fraud investigation|trump\S*|white house|americans|nation(?:al|wide|['’]s)?|u\.s\.|us|(?:most|some|more|many) states|states? attorneys|studies|study|interview|first look|survival guide|lockdown|agenda|priorities|supreme court|google|openai|nvidia|meta|forecast\w*|stocks?|startups?|racist|newsletter|roundup|morning|obituary|dies|died|remember\w*|"
                            r"visit|playlist|film|students|teens|churches|faith|rally|protest\w*|vigil|clergy|ap (?:analysis|finds)|takeaways|census|business owners|won the|wins)\b")


def news_policy(topic, marker, allow=r"trump\S*"):
    """Build a housing_policy() for another subject."""
    def test(title, summary, state, local):
        named = re.search(rf"(?<!\w)(?:{NAMES.get(state, 'zzz')})(?!\w)", title)  # a governor's answer to Trump is state news
        if not topic.search(title) or not marker.search(f"{title}. {summary}") or NOT_POLICY_NEWS.search(re.sub(rf"(?i)\b(?:{allow})\b", "", title) if named or allow != r"trump\S*" else title) or FEDERAL.search(title) or re.search(r"(?i)\b(?:recounts?|midterms?|polls?|candidates?|endorse\w*|q&a|explained|roundup)\b", title):
            return False
        return bool(re.search(rf"(?<!\w)(?:{re.sub(COMPANIES, '', local)}|{NAMES.get(state, 'zzz')}|{state})(?!\w)", f"{title}. {summary}"))
    return test


COST_TOPIC = re.compile(r"(?i)\b(?:affordab\w+|cost of living|(?:utility|electric\w*|energy|heating|water|gas|sewer|power) (?:bills?|rates?|costs?|prices?|assistance|shutoffs?)|rate (?:hikes?|increases?|cases?)|ratepayers?|electricity|minimum wage|paid (?:family |sick |medical )*leave|price goug\w+|junk fees?|"
                        r"snap|food (?:stamps|assistance|insecurity|aid|banks?)|(?:property|income|sales|gas|millionaires?) tax(?:es)?|tax (?:relief|cuts?|credits?|hikes?|rebates?|bills?)|"
                        r"(?:public|mass) trans(?:it|portation)|transit|mbta|septa|(?:bus|train|rail|subway|ferry) (?:service|fares?|lines?|routes?|riders?)|fares?|tolls?|(?:public )?libraries|public (?:parks?|works)|drinking water|(?:state|city|town|county) budgets?|budget (?:gap|deficit|shortfall|cuts?)|"
                        r"unemployment (?:benefits|insurance)|(?:auto|car|home|property) insurance|insurance (?:rates?|premiums?)|municipal grocery|grocery stores?|pricing change|wealth tax|tax on|infrastructure)\b")
COST_POLICY = re.compile(r"(?i)\b(?:laws?|legislat\w+|lawmakers?|bills? (?:would|to)|gov|governor|mayor|council\w*|commission\w*|supervisors|officials|regulators?|public utilit\w+|(?:state|city|town|county|school|transit) (?:budget|board|funding|program|agency|department|leaders|officials|aid)|"
                         r"school districts?|voters (?:approved|rejected)|override|ballot|subsid\w+|department of|attorney general|taxpayers?|mbta|septa|authority|federal (?:cuts|funding|aid)|municipal|nv energy|utility)\b")
SCHOOL_TOPIC = re.compile(r"(?i)\b(?:educat\w+|schools?|superintendents?|classrooms?|teachers?|students|literacy|k-12|colleges?|universit(?:y|ies)|tuition|scholarships?|student (?:loans?|debt)|child ?care|day ?cares?|pre-?k|preschools?|early childhood|head start|after-?school|(?:free|summer) (?:meals?|lunch(?:es)?|breakfasts?)|"
                          r"foster (?:care|children|kids|youth)|child (?:welfare|poverty|protective)|juvenile justice|children[’']s services|kids|children)\b")
SCHOOL_POLICY = re.compile(r"(?i)\b(?:laws?|legislat\w+|lawmakers?|bills? (?:would|to)|gov|governor|mayor|council\w*|commission\w*|supervisors|regents|trustees|superintendents?|school (?:boards?|districts?|committee|funding|budgets?|closures?|officials|leaders)|public schools?|state (?:budget|board|funding|program|agency|department|officials|leaders|aid|data)|"
                           r"department of|education department|subsid\w+|taxpayers?|voters|ballot|enrollment|federal (?:cuts|funding|aid)|(?:teachers?|faculty) unions?|collective bargaining|policy|policies)\b")
education_policy = news_policy(SCHOOL_TOPIC, SCHOOL_POLICY, r"students|teens|books")
affordability_policy = news_policy(COST_TOPIC, COST_POLICY)
tech_policy = news_policy(TECH_TOPIC, TECH_POLICY)
democracy_policy = news_policy(DEMOCRACY_TOPIC, DEMOCRACY_POLICY)


def by_official(author, title, summary, state):
    """True when an opinion piece was written by one of the officials we follow."""
    names = NAMES.get(state, "zzz")
    if re.search(r"(?i)\b(?:former|ex-|u\.?s\.? (?:sen|rep)|congress)", f"{author} {summary[-250:]}") and not re.search(rf"(?<!\w)(?:{names})(?!\w)", author):
        return False
    return bool(re.search(rf"(?<!\w)(?:{names}|Govs?\.|Mayor|Attorney General|AG|State Sens?\.|State Reps?\.|Assembly\w+|Del\.)(?!\w)", author)
                or re.match(rf"(?i:(?:op-ed|opinion|commentary): )?(?:Gov\.|Mayor|AG|Attorney General)? ?(?:\w+ )?(?:{names}):", title)
                or re.search(rf"(?i)\b(?:is|are|serves? as|i am|as) (?:the |a |an |your |our )?(?:\w+(?:['’]s)? ){{0,3}}{OFFICE}\b", summary))


def acted(title, summary, state, local):
    """True when the headline, or the first line under it, has officials doing something."""
    if ruling(title, state, local) or LOCAL_BAN.search(title):
        return True
    if (RACE.search(title) and not re.search(r"(?i)\bcertif", title)) or COURT.search(title):
        return False
    named = NAMES.get(state, "zzz")
    if FEDERAL.search(title) and not re.search(rf"(?<!\w)(?:{named}|Gov\.|AG|Mayor|[Ll]awmakers|Attorney General)(?!\w)", title):
        return False
    who, place = _who(state, local)
    # "Advocates urge lawmakers to ...": the officials are being asked, not acting.
    ask = re.search(r"(?i)\b(?:urg(?:es?|ing)|press(?:es|ing)?|pressures?|ask(?:s|ing)?|calls? (?:on|for)|demands?|wants?) (?:\S+ ){0,4}?(?:lawmakers|legislat\w+|gov\.?|governor|state|officials|council|mayor)\b", title)
    if ask and not re.search(rf"{who}|{place}", title[:ask.start()]):
        return False
    if re.match(r"(?i)(?:\S+ ){0,5}?(?:workers|residents|unions?|supporters|advocates|activists|groups?|seiu(?: \w+)?|parents|teachers|nurses|coalition) (?:demands?|wants?|calls?|urges?|push(?:es)?|press(?:es)?|embattled|protests?|rally|rallies|condemns?|warns?)\b", title) \
            or re.match(r"New .+ tool helps", title):
        return False
    if re.search(rf"{who}(?:(?![.?!;] ).){{0,40}}?\s{DOES}(?!\w)|{who} {SOON} |{place}(?: \w+ly)? (?:{DOES}|{SOON})(?!\w)", title):
        return True
    first = re.split(r"(?<=[a-z\d”\"])[.?!] ", summary)[0]
    if "?" in title or not re.search(who, title) or RACE.search(first) or FEDERAL.search(first):
        return False
    return bool(re.search(rf"{who}(?: \w+){{0,2}} {DOES}(?!\w)", first))


def involved(title, summary, state, local):
    """A looser acted(), used only to fill thin sections: an official does something anywhere in the headline or summary."""
    if RACE.search(title) or FEDERAL.search(title) or COURT.search(title) or "?" in title \
            or re.search(r"(?i)\b(?:advocates|activists|residents|protest\w*|rally|commentary|opinion|charged|arrest\w*|deputy|jail\w*|killed|dead|died|exit interview|survival guide|dispatch|morning notes|daily news|clergy|families|business owners|owners|holiday ads|women|asking|testify|renames?|trump administration (?:sues|challenges)|needs?|hurricanes?)\b", title):
        return False
    who = (rf"(?:(?<!\w)(?:{NAMES.get(state, 'zzz')})(?!\w)|(?i:\b(?:gov\.|governor|attorney general|secretary of state|treasurer|comptroller|lawmakers|legislators?|legislature|state (?:senators?|rep\w*|senate|house|officials|agency|regulators|department)|"
           rf"general assembly|mayor|city council\w*|council(?:members?|ors?)?|commissioners?|county (?:board|council|officials|commission\w*)|supervisors|city officials|town board|public (?:utilities|service) commission|department of \w+)))")
    if not re.search(rf"{who}|(?<!\w)(?:{local}|[Ss]tate)(?!\w)", title):
        return False
    return bool(re.search(rf"{who}(?:(?![.?!;] ).){{0,40}}?\s(?:has |have |is |are |will )?{DOES}(?!\w)", f"{title}. {summary}"))


COMPANIES = r"\|?(?:Xcel|Eversource|BGE|ComEd|Ameren|DTE|Consumers Energy|NV Energy|PSE&G|PNM|Con Ed|PGE|PECO|PPL|Dominion|Puget|We Energies|Duke Energy|CPS Energy|ERCOT)(?=\||$)"


def _who(state, local):
    local = re.sub(COMPANIES, "", local)
    return (rf"(?<![\w-])(?<!Trump )(?<!Biden )(?<!federal )(?:{ACTOR}|(?:{NAMES.get(state, 'zzz')})(?:['’]s?)?)(?![\w'’-])",
            rf"(?:(?<!\w)(?<!of )(?<!As )(?<!While )(?:{local})(?: (?:officials?|leaders|city|county))?|^State)")


def leads(title, state, local):
    """True when the headline opens with the official acting, not with a reaction to it."""
    who, place = _who(state, local)
    return bool(re.match(rf"(?:\S+ ){{0,3}}?(?:{who}|{place})(?: \S+){{0,2}} (?:{DOES}|{SOON})(?!\w)", title))


STOP = set("""a an and are as at be been before after by for from has have he her his how in into is it its may more new not of off on or our out over says said say she so
than that the their them they this to up was we were what when where who why will with would could about against amid all also can do does if just like make makes most no now one own two
state states gov governor officials lawmakers legislature bill bills law laws plan plans year years first back get gets next last week day here there under through while during other some
january february march april june july august september october november december monday tuesday wednesday thursday friday saturday sunday 2026 2027 percent million billion""".split())


def stems(text):
    text = re.sub(r"[ʻ‘]|[’'](?!\w)|(?<!\w)'", "", text.lower())  # quotation marks and okinas
    # A change of speaker gets told many ways: "speaker-apparent", "to step down as House speaker", "run for House speaker".
    # So does joining the federal school tax credit: "opts into Trump's voucher program", "says no to education tax credit".
    text = re.sub(r"(?:federal |trump\S* |school |education |private |scholarship |freedom |tuition )+(?:tax[- ]credits?|scholarships?|vouchers?|education)(?: tax[- ]credits?)?(?: program| scheme| decision)?|trump\S* tax[- ]credits?(?: program)?", " schvouc optfed credfed scholfed ", text)
    text = re.sub(r"speaker-(?:in-waiting|apparent)|(?:next|run for|step down as|another term as|become the next) (?:\w+\.? )?(?:house )?speaker\b|speaker (?:vote|race|fight)", " speakership successor vacancy handover ", text)
    text = re.sub(r"[’']s\b", "", text).replace("’", "'").replace("health care", "healthcare").replace("citizens united", "dark money")
    return {re.sub(r"(?:ing|ed|es|s|ly|ion|ions)$", "", w)[:7] for w in re.findall(r"[a-z][a-z'-]{2,}|\d[\d,.]*\d", text) if w not in STOP}


# Words common to many unrelated stories count for less when comparing two of them.
COMMON = stems("budget request data center county council city health healthcare medicaid department commission proposed proposal approve passes vote legislative "
               "session committee house senate democrats republicans federal public trump administration board amid seeks funding")


def words(title, summary, state="", name=""):
    """What a story is about, as word stems: the headline's, then all of them. Officials' and the state's names don't count."""
    skip = stems(re.sub(r"[^\w\s'’-]", " ", NAMES.get(state, "")) + f" {name} {name}s {name}'s")
    t = stems(title) - skip
    return t, t | (stems(summary) - skip)


def weights(pairs):
    """How telling each word is: rare words matter, ones in every story don't."""
    seen = {}
    for _, every in pairs:
        for w in every:
            seen[w] = seen.get(w, 0) + 1
    n = max(len(pairs), 50) + 1
    return {w: math.log(n / c) * (.4 if w in COMMON else 1) for w, c in seen.items()}


def same_subject(a, b, idf, close=False):
    """a and b are words(...) pairs from the same state. `close`: they are in the same section too, so less overlap will do."""
    def share(x, y):
        small = min(sum(idf[w] for w in x), sum(idf[w] for w in y))
        return sum(idf[w] for w in x & y) / small if small else 0
    n, m = len(a[0] & b[0]), len(a[1] & b[1])
    score = max(share(a[1], b[1]), .8 * share(a[0], b[1]), .8 * share(b[0], a[1]))
    if close and (score >= .28 and m >= 3 or score >= .23 and n >= 2 and m >= 4 or score >= .4 and n >= 2):
        return True
    return score >= .42 and m >= 5 or score >= .29 and (n >= 2 and m >= 4 or n >= 3)
