# Trifecta Tracker

Political news from the 22 states with Democratic trifectas. Browse by state or by issue.
Also covers "2/3 states", where Democrats hold the governor's office and one chamber (`twoThirds` in `data/states.json`).

- `index.html`, `style.css`, `app.js`: the site. No build step.
- `data/states.json`: states and the outlets followed in each. Add or remove outlets here.
- `data/news.json`: the collected stories, rewritten by the fetcher.
- `data/bills.json`: in-progress and completed legislation, by state and issue. Edited by hand, not by the fetcher. `checked` is the day the statuses were last confirmed; `date` can be a day, a month or a year.
- `scripts/fetch_news.py`: reads every outlet's feed (Python standard library only).
- `scripts/officials.py`: keeps only stories about what officials and public agencies are doing, relevant court rulings and op-eds written by officials, and finds stories on the same subject. Update the names in `NAMES` when offices change hands.
- `scripts/categories.py`: the keyword rules that sort stories into topics.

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
