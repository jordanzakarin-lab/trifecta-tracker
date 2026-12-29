# Trifecta Tracker

Political news from the 22 states with Democratic trifectas. Browse by state or by issue.
Also covers "2/3 states", where Democrats hold the governor's office and one chamber (`twoThirds` in `data/states.json`).

- `index.html`, `style.css`, `app.js`: the site. No build step.
- `social.jpg`: the map shown when the site is linked (1200 by 630), over a [photo of the Wisconsin State Capitol](https://www.loc.gov/pictures/item/2011632202/) by Carol M. Highsmith (Library of Congress, no known restrictions). It is a fixed picture, so remake it when the map changes.
- `data/states.json`: states and the outlets followed in each. Add or remove outlets here. An outlet that refuses automated reading three updates in a row (or in its robots.txt) is moved to the "Read directly" links and not checked again.
- `data/news.json`: the collected stories, rewritten by the fetcher.
- `data/bills.json`: in-progress and completed legislation, by state and issue. Bills are added by hand or by `scripts/find_bills.py` (entries with `auto`). `checked` at the top is the day statuses were last confirmed by hand; `date` can be a day, a month or a year. A bill with a `track` list updates itself (see below).
- `scripts/find_bills.py`: once a day, reads each state's 2027 bill list from LegiScan and adds the ones worth following. `LEADERS`, `TOPICS`, `PER_TOPIC` and `FILL_TO` tune it; update `LEADERS` when leadership changes.
- `scripts/update_bills.py`: looks up each numbered bill that has a `track` list, updates its status, and moves it to `completed` when signed or `stopped` when vetoed or dead. CA, DE, MA, MI, NV, NJ, NY, VA and WA are read from the legislature's records; each reader's comment shows how to write `track`. All other states use LegiScan once a day (`"track": ["2027/HB101"]`; needs the `LEGISCAN_KEY` repository secret). Maine's signings aren't in LegiScan, so move those by hand. Only laws signed in 2027 or later are listed. Add `"companions": true` when the listed bills are versions of one bill; without it, an entry with several bills is shown as a package, with each bill's status in `parts`. Bills added by `find_bills.py` also get `details` (lead sponsors, LegiScan's description or, if that only repeats the title or cites sections of law, the opening of the bill's text), refreshed when LegiScan's record changes; the site doesn't show it. A status change is kept in `was` and `moved`; steps forward are highlighted on the site for two days (`FRESH` in `app.js`).
- `scripts/fetch_news.py`: reads every outlet's feed (Python standard library only). Shows the past week first; `KEEP_DAYS` (14) and `FILL_TO` (10) control how far back thin sections reach. Associated Press stories come from the outlets in `WIRE`, because AP doesn't allow automated reading of its own site. Each is listed once, under its strongest topic in the one state picked by `wire_state`, and saved with `wire`: `state` for a story that names its state up front, `roundup` for one about several states, listed under the one it mentions most.
- `scripts/officials.py`: keeps only stories about what officials and public agencies are doing, relevant court rulings and op-eds written by officials, and finds stories on the same subject. Update the names in `NAMES` when offices change hands.
- `scripts/categories.py`: the keyword rules that sort stories into topics. School, college and child care stories go to Education & Kids, never Affordability.

## Run it locally

    python3 scripts/fetch_news.py
    python3 -m http.server 8000

Then open http://localhost:8000.

## Put it online

Push to GitHub on a branch named `main`, then in the repository's Settings > Pages set the source to
"GitHub Actions". The included workflow refreshes the news and republishes every three hours.

## When control changes

A state's `since` value in `data/states.json` is the year its trifecta began. Remove a state's entry
when it loses its trifecta, and add one when a state gains one.
