{
const TOPICS = [
  ['healthcare', 'Healthcare'],
  ['affordability', 'Affordability'],
  ['education', 'Education & Kids'],
  ['tech', 'Tech'],
  ['democracy', 'Democracy & Rights'],
  ['housing', 'Housing'],
];
const COVERS = {
  affordability: 'Prices, utility bills, public services and efforts to bring down costs for families.',
  education: 'Schools, colleges, child care, school meals and services for children.',
  tech: 'AI, data centers, privacy, social media and other technology policy.',
  democracy: 'Voting, elections, money in politics, ethics, civil rights and immigrants’ rights.',
};
const MAX_AGE = 14; // days
// Tile map, [column, row] for each state.
const GRID = {AK:[0,0],ME:[11,0],WI:[6,1],VT:[10,1],NH:[11,1],WA:[1,2],ID:[2,2],MT:[3,2],ND:[4,2],MN:[5,2],IL:[6,2],MI:[7,2],NY:[9,2],MA:[10,2],RI:[11,2],
  OR:[1,3],NV:[2,3],WY:[3,3],SD:[4,3],IA:[5,3],IN:[6,3],OH:[7,3],PA:[8,3],NJ:[9,3],CT:[10,3],CA:[1,4],UT:[2,4],CO:[3,4],NE:[4,4],MO:[5,4],KY:[6,4],WV:[7,4],VA:[8,4],MD:[9,4],DE:[10,4],
  AZ:[2,5],NM:[3,5],KS:[4,5],AR:[5,5],TN:[6,5],NC:[7,5],SC:[8,5],OK:[4,6],LA:[5,6],MS:[6,6],AL:[7,6],GA:[8,6],HI:[0,7],TX:[4,7],FL:[9,7]};
const TAKES_OFFICE = 2027; // trifectas won in November 2026

const $ = id => document.getElementById(id);
const view = $('view');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const href = u => /^https?:\/\//.test(u) ? esc(u) : '#home';
const slug = name => name.toLowerCase().replace(/ /g, '-');
const topicName = id => esc(TOPICS.find(t => t[0] === id)[1]);
const pending = st => st.since >= TAKES_OFFICE && new Date().getFullYear() < TAKES_OFFICE;
const badge = st => st.twoThirds ? ' <span class="two">2/3 state</span>' : pending(st) ? ' <span class="key">New in January</span>' : '';
// Full trifectas first, then 2/3 states: [[code, state], ...]
const grouped = () => [false, true].map(two => Object.entries(states).filter(([, st]) => !!st.twoThirds === two));
let states = {}, stories = [], laws = {}, checked = '';

function day(iso) {
  const d = new Date(iso), now = new Date();
  if (d.toDateString() === now.toDateString()) return 'Today';
  return d.toLocaleDateString('en-US', {month: 'short', day: 'numeric', ...(d.getFullYear() !== now.getFullYear() && {year: 'numeric'})});
}

function story(s, opts = {}) {
  const st = states[s.state];
  return `<li class="story"><h3><a href="${href(s.url)}" target="_blank" rel="noopener">${esc(s.title)}</a></h3>` +
    (opts.summary && s.summary ? `<p>${esc(s.summary)}</p>` : '') +
    `<p class="by">${opts.state ? `<a href="#${slug(st.name)}">${esc(st.name)}</a> · ` : ''}<b>${esc(s.outlet)}</b> · <time datetime="${esc(s.date)}">${day(s.date)}</time></p></li>`;
}

// '2026-07-06', '2026-07' or '2026', as exact as the source was
function dated(date) {
  const [y, m, d] = date.split('-').map(Number);
  return !m ? String(y) : new Date(y, m - 1, d || 1).toLocaleDateString('en-US', {month: d ? 'short' : 'long', year: 'numeric', ...(d && {day: 'numeric'})});
}
// Bills that moved forward stay highlighted for two full days after we see the change.
const FRESH = 3; // days, counting the day itself
const fresh = b => b.forward && Date.now() - new Date(b.moved) < FRESH * 864e5;
// "2 passed one chamber, 1 in committee"
const tally = parts => Object.entries(parts.reduce((n, p) => ({...n, [p.status]: (n[p.status] || 0) + 1}), {})).map(([s, n]) => `${n} ${s[0].toLowerCase()}${s.slice(1)}`).join(', ');
const statusOf = b => b.parts?.length > 1 ? `Package of ${b.parts.length} bills: ${tally(b.parts)}` : b.status || signed(b.date);
const change = b => b.ahead ? `${b.ahead.join(', ')} moved forward ${dated(b.moved)}` : b.was ? `Was: ${b.was[0].toLowerCase()}${b.was.slice(1)}` : '';
const signed = date => (date.length > 4 ? 'Signed ' : 'Enacted in ') + dated(date);

// The path of a bill, with the statuses (from scripts/update_bills.py) that count as each step.
const PATH = [['Planned', 'Planned for 2027'], ['Filed', 'Filed for 2027', 'Awaiting a vote'], ['In committee', 'In committee'], ['Passed one chamber', 'Passed one chamber', 'In conference committee'],
  ['Passed both chambers', 'Passed both chambers'], ['With the governor', 'Awaiting governor', 'Sent back by governor'], ['Signed', 'Signed']];
function step(b) {
  const n = b.status ? PATH.findIndex(p => p.slice(1).includes(b.status)) + 1 : PATH.length; // completed bills have no status
  return n ? `<span class="step"><span class="bar" aria-hidden="true">${PATH.map((_, i) => `<i${i < n ? ' class="on"' : ''}></i>`).join('')}</span>Step ${n} of ${PATH.length}</span>` : ''; // none for vetoed or dead bills
}
const pathKey = () => `<ol class="path">${PATH.map(([name]) => `<li>${name}</li>`).join('')}</ol>`;

const cat = b => `<span class="cat">${topicName(b.issue)}:</span> `;
// The title to show after its topic, without repeating a topic it already starts with
const afterCat = b => {
  const t = `${TOPICS.find(t => t[0] === b.issue)[1]}: `;
  return b.title.startsWith(t) ? b.title[t.length].toUpperCase() + b.title.slice(t.length + 1) : b.title;
};
// State pages already group bills by topic; lists that mix states (`st` given) name it before the title.
const law = (b, st) => `<li class="story${fresh(b) ? ' moved' : ''}"><h3>${st ? cat(b) : ''}<a href="${href(b.url)}" target="_blank" rel="noopener">${esc(st ? afterCat(b) : b.title)}</a></h3>
  ${b.status || b.was || b.parts ? `<p class="status">${fresh(b) ? '<span class="key">Moved forward</span> ' : ''}${esc(statusOf(b))}</p>` : ''}${step(b)}${change(b) ? `<p class="was">${esc(change(b))}</p>` : ''}${b.summary ? `<p>${esc(b.summary)}</p>` : ''}
  <p class="by">${st ? `<a href="#${slug(st.name)}/legislation">${esc(st.name)}</a> · ` : ''}${b.bill ? `${b.official ? `<a href="${href(b.official)}" target="_blank" rel="noopener">${esc(b.bill)}</a>` : `<b>${esc(b.bill)}</b>`} · ` : ''}${b.status ? dated(b.date) : signed(b.date)} · ${esc(b.source)}</p></li>`;

const byIssue = bills => `<div class="grid">${TOPICS.filter(([id]) => bills.some(b => b.issue === id)).map(([id, name]) =>
  `<div><h4>${esc(name)}</h4><ul>${bills.filter(b => b.issue === id).map(b => law(b)).join('')}</ul></div>`).join('')}</div>`;

// The full list on a state page
function legislation(code) {
  const l = laws[code];
  if (!l) return '';
  const auto = l.inProgress.map(b => b.checked).filter(Boolean).sort()[0], byHand = l.inProgress.some(b => !b.checked);
  const asOf = [auto && `${byHand ? 'Bills with a linked number are' : 'Bills are'} checked automatically, last on ${dated(auto)}.`,
    byHand && `${auto ? 'The rest' : 'Bills'} are listed as they stood on ${dated(checked)}.`, l.inProgress.some(b => /^Planned/.test(b.status)) && '“Planned” means lawmakers have announced a bill but not filed it.', l.inProgress.some(fresh) && 'Bills that moved forward in the past two days are highlighted.'].filter(Boolean).join(' ');
  return `<section class="band bills" id="legislation" tabindex="-1"><h2>Legislation for the 2027 session</h2>
    <h3 class="going">In progress</h3><p>${l.inProgress.length ? asOf : 'No bills on these issues have been filed or announced yet for the 2027 session.'}</p>${l.inProgress.length ? byIssue(l.inProgress) : ''}
    ${l.completed.length ? `<h3 class="done">Completed</h3><p>Signed into law in the 2027 session.</p>${byIssue(l.completed)}` : ''}
    ${l.stopped?.length ? `<h3>Vetoed or died</h3>${byIssue(l.stopped)}` : ''}</section>`;
}

// Eight bills for a state's row on the front page: four in progress and four completed,
// or more of one kind when the other runs short
function legislationShort(code, url) {
  const l = laws[code];
  if (!l) return '';
  const used = {}, n = l.inProgress.length + l.completed.length;
  // Furthest along or newest first, spread over the issues
  const take = (bills, n) => {
    const left = bills.filter(b => !fresh(b)), out = bills.filter(fresh).slice(0, n); // bills that just moved come first
    out.forEach(b => { used[b.issue] = (used[b.issue] || 0) + 1; });
    while (out.length < n && left.length) {
      const least = Math.min(...left.map(b => used[b.issue] || 0));
      const [b] = left.splice(left.findIndex(b => (used[b.issue] || 0) === least), 1);
      used[b.issue] = least + 1;
      out.push(b);
    }
    return out;
  };
  const done = [...l.completed].sort((a, b) => b.date.localeCompare(a.date));
  const open = take(l.inProgress, Math.max(4, 8 - done.length));
  const item = b => `<li${fresh(b) ? ' class="moved"' : ''}><h4>${cat(b)}<a href="${href(b.url)}" target="_blank" rel="noopener">${esc(afterCat(b))}</a></h4>
    <p><span class="${b.status ? 'going' : 'done'}">${esc(statusOf(b))}</span>${change(b) ? `<span class="was">${esc(change(b))}</span>` : ''}</p></li>`;
  return `<div class="leg"><div class="head"><h3>2027 legislation</h3>${l.completed.length ? '<p><span class="going">In progress</span> <span class="done">Completed</span></p>' : ''}<a href="${url}/legislation">${n === 1 ? 'See the bill' : n ? `All ${n} bills` : 'Legislation'}</a></div>
    ${n ? `<ul>${[...open, ...take(done, 8 - open.length)].map(item).join('')}</ul>` : '<p>Nothing filed or announced yet on these issues.</p>'}</div>`;
}

// A list that shows `n` stories and a button for the rest.
function list(items, n, opts) {
  if (!items.length) return '<p class="empty">Nothing in the past two weeks from the outlets we follow.</p>';
  const rest = items.length - n;
  return `<ul>${items.slice(0, n).map((s, i) => story(s, {...opts, summary: opts.summary || i === 0})).join('')}</ul>` +
    (rest > 0 ? `<button type="button" data-more>Show ${rest} more</button>` : '');
}

function draw(html, lists = []) {
  view.innerHTML = html;
  view.querySelectorAll('[data-list]').forEach(el => {
    const [items, n, opts] = lists[el.dataset.list];
    el.innerHTML = list(items, n, opts);
    el.querySelector('[data-more]')?.addEventListener('click', () => {
      el.innerHTML = list(items, items.length, opts);
      el.querySelectorAll('h3 a')[n].focus();
    });
  });
}

function map() {
  return `<div class="map" role="group" aria-label="Map of states">` + Object.entries(GRID).map(([c, [x, y]]) => {
    const at = `style="grid-area:${y + 1}/${x + 1}"`, st = states[c];
    return st ? `<a ${at} href="#${slug(st.name)}" class="${st.twoThirds ? 'part' : st.since >= TAKES_OFFICE ? 'new' : ''}" title="${esc(st.name)}" aria-label="${esc(st.name)}${st.twoThirds ? ', 2/3 state' : ''}">${c}${st.twoThirds ? '<small>2/3</small>' : ''}</a>`
      : `<span ${at} aria-hidden="true">${c}</span>`;
  }).join('') + '</div>';
}

function home() {
  const [full, partial] = grouped(), all = full.map(e => e[1]), fresh = all.filter(s => s.since >= TAKES_OFFICE).length;
  const later = all.some(pending);
  draw(`<div class="band hero"><div><h1>Politics and policy news from states run by Democrats</h1>
    <p>${later ? `Democrats run the governor’s office and both legislative chambers in ${all.length - fresh} states. ` +
      `<span class="key">${fresh} more</span> join in January 2027, won in the November elections.`
      : `States where Democrats run the governor’s office and both legislative chambers. <span class="key">${fresh} are new</span> as of January 2027.`}</p>
    <p><span class="two">${partial.length} are 2/3 states:</span> ${partial.map(e => esc(e[1].name)).join(', ').replace(/, ([^,]+)$/, ' and $1')}, where Democrats ${partial.some(e => pending(e[1])) ? 'will have' : 'have'} the governor and one chamber.</p></div>${map()}</div>
    <div class="band">${[full, partial].map((group, g) => (g ? `<div class="group"><h2>2/3 states</h2><p>${partial.some(e => pending(e[1])) ? 'As of January 2027, Democrats will have' : 'Democrats have'} the governor’s office and one chamber of the legislature, one short of a trifecta.</p></div>` : '') + group.map(([c, st]) => {
      const mine = stories.filter(s => s.state === c), url = '#' + slug(st.name);
      // Each story appears once per state here, in its main section where possible.
      // If that leaves a section short, it can share one with another section.
      const used = new Set(), picks = {};
      for (const pass of [0, 1, 2]) for (const [id] of TOPICS) for (const s of mine) {
        const p = picks[id] ||= [];
        if (p.length < 2 && !p.includes(s) && (pass === 2 || !used.has(s)) && (pass ? s.cats.includes(id) : s.cats[0] === id)) { p.push(s); used.add(s); }
      }
      return `<section class="state"><div class="head"><h2><a href="${url}">${esc(st.name)}</a>${badge(st)}</h2><a href="${url}">All ${esc(st.name)} news</a></div>
        <div class="cats">${TOPICS.map(([id, name]) => {
          const top = picks[id] || [];
          return `<div><h3><a href="#${id}">${esc(name)}</a></h3>${top.length ? `<ul>${top.map(s => story(s)).join('')}</ul>` : '<p class="empty">No recent stories.</p>'}</div>`;
        }).join('')}</div>${legislationShort(c, url)}</section>`;
    }).join('')).join('')}</div>`);
}

function statePage(code) {
  const st = states[code], mine = stories.filter(s => s.state === code), lists = [];
  draw(`<div class="band hero short"><div><h1>${esc(st.name)}</h1>
    <p>${st.twoThirds ? `<span class="two">2/3 state</span> ${pending(st) ? 'As of January 2027, Democrats will hold' : 'Democrats hold'} the governor’s office and the state House. Republicans hold the state Senate.` : pending(st) ? `<span class="key">New trifecta</span> Won in November 2026, takes effect in January 2027.` : `Democratic trifecta since ${st.since}.`}</p>${laws[code] ? `<a class="jump" href="#${slug(st.name)}/legislation">Legislation</a>` : ''}</div></div>
    <div class="band sections">${TOPICS.map(([id, name], i) => {
      lists.push([mine.filter(s => s.cats.includes(id)), 10, {}]);
      return `<section><div class="head"><h2>${esc(name)}</h2><a href="#${id}">All states</a></div><div data-list="${i}"></div></section>`;
    }).join('')}</div>
    ${legislation(code)}
    <div class="band outlets"><h2>Where ${esc(st.name)} stories come from</h2>
    <p>${st.sources.map(o => `<a href="${href(o.url)}" target="_blank" rel="noopener">${esc(o.name)}</a>`).join(' ')} <a href="https://apnews.com/" target="_blank" rel="noopener">The Associated Press</a></p>
    ${st.also.length ? `<h2 style="margin-top:18px">Read directly</h2><p>${st.also.map(o => `<a href="${href(o.url)}" target="_blank" rel="noopener">${esc(o.name)}</a>`).join(' ')}</p>` : ''}</div>`, lists);
}

function issuesPage() {
  draw(`<div class="band hero short"><div><h1>Browse by issue</h1><p>Pick an issue to read its news from all ${Object.keys(states).length} states.</p></div></div>
    <div class="band">${TOPICS.map(([id, name]) => {
      const seen = new Set(), top = stories.filter(s => s.cats[0] === id && !seen.has(s.state) && seen.add(s.state)).slice(0, 6);
      return `<section class="state"><div class="head"><h2><a href="#${id}">${esc(name)}</a></h2><a href="#${id}">All ${esc(name.toLowerCase())} news</a></div>
        <ul class="six">${top.map(s => story(s, {state: true})).join('')}</ul></section>`;
    }).join('')}</div>`);
}

function issuePage(id) {
  const items = stories.filter(s => s.cats.includes(id)), lists = [];
  draw(`<div class="band hero short"><div><h1>${topicName(id)}</h1><p>${COVERS[id] || 'The latest from every state.'}</p></div></div>
    <div class="band duo">${grouped().flat().map(([c, st], i) => {
      lists.push([items.filter(s => s.state === c), 2, {}]);
      return `<section><div class="head"><h2>${esc(st.name)}${badge(st)}</h2><a href="#${slug(st.name)}">All ${esc(st.name)} news</a></div><div data-list="${i}"></div></section>`;
    }).join('')}</div>`, lists);
}

// One list for every state, newest first and grouped by day. Each entry is the state's name, then the linked headline.
function newest(title, intro, entries, key = '') {
  const PAGE = 50;
  const show = n => {
    const days = [];
    entries.slice(0, n).forEach(e => { if (days.at(-1)?.[0] !== e.day) days.push([e.day, []]); days.at(-1)[1].push(e); });
    draw(`<div class="band hero short"><div><h1>${title}</h1><p>${intro}</p>${key}</div></div><div class="band newest">${days.map(([d, es]) =>
      `<section><h2>${esc(d)}</h2><ul>${es.map(e => `<li${e.moved ? ' class="moved"' : ''}><a class="where" href="#${slug(e.st.name)}${e.part || ''}">${esc(e.st.name)}</a><div><h3>${e.cat || ''}<a href="${href(e.url)}" target="_blank" rel="noopener">${esc(e.title)}</a></h3><p>${e.by}</p></div></li>`).join('')}</ul></section>`).join('')}
      ${entries.length ? '' : '<p class="empty">Nothing to show yet.</p>'}${entries.length > n ? `<button type="button" data-next>Show ${Math.min(PAGE, entries.length - n)} more</button>` : ''}</div>`);
    view.querySelector('[data-next]')?.addEventListener('click', () => { show(n + PAGE); view.querySelectorAll('.newest h3 a')[n].focus({preventScroll: true}); });
  };
  show(PAGE);
}

function newestStories() {
  newest('Newest stories', `The latest from all ${Object.keys(states).length} states, newest first.`, [...stories].sort((a, b) => b.date.localeCompare(a.date)).map(s => (
    {st: states[s.state], title: s.title, url: s.url, by: `<b>${esc(s.outlet)}</b>`, day: new Date(s.date).toLocaleDateString('en-US', {weekday: 'long', month: 'long', day: 'numeric'})})));
}

function newestBills() {
  const all = Object.entries(laws).flatMap(([c, l]) => [...l.inProgress, ...l.completed, ...l.stopped || []].map(b => [b, states[c]])).filter(([, st]) => st);
  newest('Newest legislation', 'Bills for the 2027 session from every state, ordered by the date of their latest step. The bar on each bill shows how far along it is:', all.sort(([a], [b]) => b.date.localeCompare(a.date)).map(([b, st]) => (
    {st, cat: cat(b), title: afterCat(b), url: b.url, part: '/legislation', moved: fresh(b), day: dated(b.date),
      by: [`${fresh(b) ? '<span class="key">Moved forward</span> ' : ''}${step(b)}<b>${esc(statusOf(b))}</b>`, b.bill && (b.official ? `<a href="${href(b.official)}" target="_blank" rel="noopener">${esc(b.bill)}</a>` : esc(b.bill))].filter(Boolean).join(' · ')})), pathKey());
}

function results(q) {
  const words = q.toLowerCase().split(/\s+/);
  const match = text => words.every(w => text.toLowerCase().includes(w));
  const hits = stories.filter(s => match(`${s.title} ${s.summary} ${s.outlet} ${states[s.state].name}`));
  const found = Object.entries(laws).flatMap(([c, l]) => [...l.inProgress, ...l.completed, ...l.stopped || []].map(b => [b, states[c]])).filter(([b, st]) => match(`${b.title} ${b.status || ''} ${b.summary} ${b.bill || ''} ${st.name}`));
  draw(`<div class="band hero short"><div><h1>${hits.length} ${hits.length === 1 ? 'story' : 'stories'} for “${esc(q)}”</h1></div></div>
    <div class="band sections"><section class="wide">${hits.length ? '<div data-list="0"></div>' : '<p class="empty">Try fewer words, or a state or outlet name.</p>'}</section>
    ${found.length ? `<section class="wide"><div class="head"><h2>Legislation</h2></div><ul>${found.map(([b, st]) => law(b, st)).join('')}</ul></section>` : ''}</div>`,
    [[hits, 20, {state: true, summary: true}]]);
}

function route(scroll = true) {
  const [page, part] = location.hash.slice(1).split('/'), id = ({'data-centers': 'tech', ai: 'tech', economy: 'affordability', 'workers-rights': 'housing'})[page] || page; // old addresses still work
  const code = Object.keys(states).find(c => slug(states[c].name) === id);
  $('state-pick').value = code ? id : 'home';
  const issue = TOPICS.some(t => t[0] === id), onIssues = issue || id === 'issues';
  const links = onIssues ? TOPICS : grouped().flat().map(([, s]) => [slug(s.name), s.twoThirds ? `${s.name} (2/3)` : s.name]);
  $('strip').setAttribute('aria-label', onIssues ? 'Issues' : 'States');
  $('strip').innerHTML = links.map(([h, n]) => `<a href="#${h}"${h === id ? ' aria-current="page"' : ''}>${esc(n)}</a>`).join('');
  const latest = {'newest-stories': newestStories, 'newest-legislation': newestBills}[id];
  $('by-state').toggleAttribute('aria-current', !onIssues && !latest);
  $('by-newest').toggleAttribute('aria-current', id === 'newest-stories');
  $('by-bills').toggleAttribute('aria-current', id === 'newest-legislation');
  $('by-issue').toggleAttribute('aria-current', onIssues);
  document.title = code ? `${states[code].name} | Trifecta Tracker` : issue ? `${TOPICS.find(t => t[0] === id)[1]} | Trifecta Tracker` : latest ? `${id === 'newest-stories' ? 'Newest stories' : 'Newest legislation'} | Trifecta Tracker` : 'Trifecta Tracker';
  if (code) statePage(code); else if (issue) issuePage(id); else if (onIssues) issuesPage(); else if (latest) latest(); else home();
  const tab = document.querySelector('#strip [aria-current]');
  $('strip').scrollLeft = tab ? tab.offsetLeft - $('strip').clientWidth / 2 : 0;
  const target = code && part === 'legislation' && $('legislation');
  if (target) { target.scrollIntoView(); target.focus({preventScroll: true}); } else if (scroll) scrollTo(0, 0);
}

$('state-pick').addEventListener('change', e => { location.hash = e.target.value; });
$('q').addEventListener('input', e => { const q = e.target.value.trim(); q.length > 1 ? results(q) : route(false); });
$('search').addEventListener('submit', e => e.preventDefault());
addEventListener('hashchange', () => { $('q').value = ''; route(); });
addEventListener('claude:export', e => e.detail.setRows('#view', stories.map(s => (
  {State: states[s.state].name, Topic: s.cats.map(c => TOPICS.find(t => t[0] === c)[1]).join(', '), Headline: s.title, Outlet: s.outlet, Date: s.date.slice(0, 10), Link: s.url}))));

const load = f => fetch(f, {cache: 'no-cache'}).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
Promise.all([load('data/states.json'), load('data/news.json'), load('data/bills.json').catch(() => ({}))]).then(([a, b, c]) => {
  states = a;
  laws = c.states || {};
  checked = c.checked;
  stories = b.stories.filter(s => Date.now() - new Date(s.date) < MAX_AGE * 864e5);
  $('state-pick').insertAdjacentHTML('beforeend', grouped().map((g, i) => `<optgroup label="${i ? '2/3 states' : 'Trifectas'}">${g.map(([, s]) => `<option value="${slug(s.name)}">${esc(s.name)}</option>`).join('')}</optgroup>`).join(''));
  $('updated').textContent = 'Last updated ' + new Date(b.updated).toLocaleString('en-US', {dateStyle: 'long', timeStyle: 'short'}) + '.';
  route(false);
}).catch(() => { view.innerHTML = '<p class="band empty">The stories didn’t load. Refresh the page to try again.</p>'; });
}
