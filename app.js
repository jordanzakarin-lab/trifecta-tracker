{
const TOPICS = [
  ['healthcare', 'Healthcare'],
  ['economy', 'Economy'],
  ['data-centers', 'Data centers'],
  ['democracy', 'Democracy'],
  ['workers-rights', 'Workers’ rights'],
];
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
const topicName = id => TOPICS.find(t => t[0] === id)[1];
const pending = st => st.since >= TAKES_OFFICE && new Date().getFullYear() < TAKES_OFFICE;
let states = {}, stories = [];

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

// A list that shows `n` stories and a button for the rest.
function list(items, n, opts) {
  if (!items.length) return '<p class="empty">Nothing in the past few months from the outlets we follow.</p>';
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
    return st ? `<a ${at} href="#${slug(st.name)}" class="${st.since >= TAKES_OFFICE ? 'new' : ''}" title="${esc(st.name)}" aria-label="${esc(st.name)}">${c}</a>`
      : `<span ${at} aria-hidden="true">${c}</span>`;
  }).join('') + '</div>';
}

function home() {
  const all = Object.values(states), fresh = all.filter(s => s.since >= TAKES_OFFICE).length;
  const later = all.some(pending);
  draw(`<div class="band hero"><div><h1>State news from ${all.length} Democratic trifectas</h1>
    <p>${later ? `Democrats run the governor’s office and both legislative chambers in ${all.length - fresh} states. ` +
      `<span class="key">${fresh} more</span> join in January 2027, won in the November elections.`
      : `States where Democrats run the governor’s office and both legislative chambers. <span class="key">${fresh} are new</span> as of January 2027.`}</p>
    <p>Pick a state on the map, or scroll through all of them below.</p></div>${map()}</div>
    <div class="band">${Object.entries(states).map(([c, st]) => {
      const mine = stories.filter(s => s.state === c), url = '#' + slug(st.name);
      // Each story appears once per state here, in its main section where possible.
      const used = new Set(), picks = {};
      for (const main of [true, false]) for (const [id] of TOPICS) for (const s of mine) {
        const p = picks[id] ||= [];
        if (p.length < 2 && !used.has(s) && (main ? s.cats[0] === id : s.cats.includes(id))) { p.push(s); used.add(s); }
      }
      return `<section class="state"><div class="head"><h2><a href="${url}">${esc(st.name)}</a>${pending(st) ? ' <span class="key">New in January</span>' : ''}</h2><a href="${url}">All ${esc(st.name)} news</a></div>
        <div class="cats">${TOPICS.map(([id, name]) => {
          const top = picks[id] || [];
          return `<div><h3>${name}</h3>${top.length ? `<ul>${top.map(s => story(s)).join('')}</ul>` : '<p class="empty">No recent stories.</p>'}</div>`;
        }).join('')}</div></section>`;
    }).join('')}</div>`);
}

function statePage(code) {
  const st = states[code], mine = stories.filter(s => s.state === code), lists = [];
  draw(`<div class="band hero short"><div><h1>${esc(st.name)}</h1>
    <p>${pending(st) ? `<span class="key">New trifecta</span> Won in November 2026, takes effect in January 2027.` : `Democratic trifecta since ${st.since}.`}</p></div></div>
    <div class="band sections">${TOPICS.map(([id, name], i) => {
      lists.push([mine.filter(s => s.cats.includes(id)), i < 2 ? 5 : 4, {}]);
      return `<section><div class="head"><h2>${name}</h2></div><div data-list="${i}"></div></section>`;
    }).join('')}</div>
    <div class="band outlets"><h2>Where ${esc(st.name)} stories come from</h2>
    <p>${st.sources.map(o => `<a href="${href(o.url)}" target="_blank" rel="noopener">${esc(o.name)}</a>`).join(' ')}</p>
    ${st.also.length ? `<h2 style="margin-top:18px">Read directly</h2><p>${st.also.map(o => `<a href="${href(o.url)}" target="_blank" rel="noopener">${esc(o.name)}</a>`).join(' ')}</p>` : ''}</div>`, lists);
}

function results(q) {
  const words = q.toLowerCase().split(/\s+/);
  const hits = stories.filter(s => {
    const t = `${s.title} ${s.summary} ${s.outlet} ${states[s.state].name}`.toLowerCase();
    return words.every(w => t.includes(w));
  });
  draw(`<div class="band hero short"><div><h1>${hits.length} ${hits.length === 1 ? 'story' : 'stories'} for “${esc(q)}”</h1></div></div>
    <div class="band sections"><section class="wide">${hits.length ? '<div data-list="0"></div>' : '<p class="empty">Try fewer words, or a state or outlet name.</p>'}</section></div>`,
    [[hits, 20, {state: true, summary: true}]]);
}

function route(scroll = true) {
  const id = location.hash.slice(1);
  const code = Object.keys(states).find(c => slug(states[c].name) === id);
  $('state-pick').value = code ? id : 'home';
  document.querySelectorAll('#states a').forEach(a => a.toggleAttribute('aria-current', a.hash === '#' + (code ? id : 'home')));
  document.title = code ? `${states[code].name} | Trifecta Tracker` : 'Trifecta Tracker';
  if (code) statePage(code); else home();
  const tab = document.querySelector('#states [aria-current]');
  if (tab) $('states').scrollLeft = tab.offsetLeft - $('states').clientWidth / 2;
  if (scroll) scrollTo(0, 0);
}

$('state-pick').addEventListener('change', e => { location.hash = e.target.value; });
$('q').addEventListener('input', e => { const q = e.target.value.trim(); q.length > 1 ? results(q) : route(false); });
$('search').addEventListener('submit', e => e.preventDefault());
addEventListener('hashchange', () => { $('q').value = ''; route(); });
addEventListener('claude:export', e => e.detail.setRows('#view', stories.map(s => (
  {State: states[s.state].name, Topic: s.cats.map(topicName).join(', '), Headline: s.title, Outlet: s.outlet, Date: s.date.slice(0, 10), Link: s.url}))));

const load = f => fetch(f, {cache: 'no-cache'}).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
Promise.all([load('data/states.json'), load('data/news.json')]).then(([a, b]) => {
  states = a;
  stories = b.stories;
  $('state-pick').insertAdjacentHTML('beforeend', Object.values(states).map(s => `<option value="${slug(s.name)}">${esc(s.name)}</option>`).join(''));
  $('states').innerHTML = '<a href="#home">All states</a>' + Object.values(states).map(s => `<a href="#${slug(s.name)}">${esc(s.name)}</a>`).join('');
  $('updated').textContent = 'Last updated ' + new Date(b.updated).toLocaleString('en-US', {dateStyle: 'long', timeStyle: 'short'}) + '.';
  route(false);
}).catch(() => { view.innerHTML = '<p class="band empty">The stories didn’t load. Refresh the page to try again.</p>'; });
}
