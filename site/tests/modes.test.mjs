import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import { css, html, motion, offDesk, outsideMedia, blocks } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';
import { faces, palette, ratio, resolve } from './colour.mjs';
import { boot, node } from './boot.mjs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const privacy = read('privacy.html');
const pages = { 'index.html': html, 'privacy.html': privacy, 'terms.html': read('terms.html'), 'confirm.html': read('confirm.html') };
const laptop = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
const MODES = ['light', 'dark'];

const words = (sel, text = outsideMedia) => declared(sel, text).color;
const face = (sel, text = outsideMedia) => declared(sel, text).background ?? declared(sel, text)['background-color'];

const WORDS = [
  ['the page', words('body'), face('body')],
  ['a link in a window', words('a'), face('.tile-body')],
  ['a link in the top bar', words('a'), face('.nav')],
  ['the hero on the desk', words('.hero'), face('.hero')],
  ['the hero in the welcome window', words('.welcome', laptop), face('.welcome', laptop)],
  ['the hero on the welcome page', words('.welcome', laptop), face('.welcome-page')],
  ['the small print in the welcome window', words('.hero .privacy', laptop), face('.welcome-page')],
  ['an email', words('input'), face('input')],
  ['the email hint', words('input::placeholder'), face('input')],
  ['a joined note', words('.form-note[data-state=ok]'), face('.form-note[data-state=ok]')],
  ['an error note', words('.form-note[data-state=error]'), face('.form-note[data-state=error]')],
  ['a window', words('.window'), face('.window')],
  ['a caption', words('.caption'), face('.window')],
  ['the name on the blue bar', words('.window-name'), face('.window-bar')],
  ['the name on a quiet bar', words('.inactive>.window-bar .window-name'), face('.inactive>.window-bar')],
  ['the bar buttons', words('.window-bar i'), face('.window-bar i')],
  ['a card', words('.tile'), face('.tile')],
  ['a card page', words('.tile'), face('.tile-body')],
  ['the soon line', words('.say .soon'), face('.tile-body')],
  ['the chat names', words('.chat dt'), face('.chat')],
  ['the chat months', words('.chat time'), face('.chat')],
  ['the chat', words('.tile'), face('.chat')],
  ['a day label', words('.label'), face('.label')],
  ['the clock', words('.clock'), face('.clock')],
  ['a letter', words('.window'), face('.letter')],
  ['a quiet note tab', words('.note-tab'), face('.note-tab')],
  ['the picked note tab', words('.note-tab[aria-selected="true"]'), face('.note-tab')],
  ['the founder line', words('.founder span'), face('[role="tabpanel"]')],
  ['the founder name', words('.founder strong'), face('[role="tabpanel"]')],
  ['a button', words('.bevel'), face('.bevel')],
  ['the bottom bar', words('.taskbar'), face('.taskbar')],
  ['the clock in the bar', words('.tray'), face('.tray')],
  ['the word in the switch', words('.mode-switch'), face('.mode-switch')],
  ['the picture on the knob', words('[data-mode=dark] .moon'), face('.mode-switch::before')],
  ['a hovered speaker', words('.bevel'), declared('.speaker:hover').background],
  ['start on a laptop', words('.taskbar .start', laptop), 'var(--pink)'],
  ['home on a laptop', words('.taskbar .join-now', laptop), face('.taskbar .join-now', laptop)],
  ['the footer', words('.foot'), face('.foot')],
  ['the made by hand line in the footer', words('.meta'), face('.foot')],
  ['a footer link', words('.credits a'), face('.foot')],
  ['a desk icon name', words('.desk-icon span'), 'var(--desk)'],
  ['a picked desk icon name', words('.desk-icon:focus span'), declared('.desk-icon:focus span').background],
  ['marked words', declared('::selection').color, declared('::selection').background],
];
const ring = (sel, text = offDesk) => declared(sel, text)['outline-color'] ?? declared(sel, text).outline?.match(/var\(--[\w-]+\)/)?.[0];
const RINGS = [
  ['anything in a card', ring(':focus-visible'), face('.tile')],
  ['anything on a card page', ring(':focus-visible'), face('.tile-body')],
  ['anything in the bottom bar', ring(':focus-visible'), face('.taskbar')],
  ['the top bar', ring(':focus-visible'), face('.nav')],
  ['the logo on a laptop desk', ring('.wordmark:focus-visible', laptop), 'var(--desk)'],
  ['a button', ring('.bevel:focus-visible'), face('.bevel')],
  ['a hovered speaker', ring('.bevel:focus-visible'), 'var(--hover)'],
  ['the switch on a laptop', ring('.mode-switch:focus-visible', laptop), 'var(--desk)'],
  ['a note tab', ring('.note-tab:focus-visible'), face('.note-tab')],
  ['a sticker', ring('.gif:focus-visible'), face('.sheet')],
  ['a toy', ring('.toy:focus-visible'), face('.toys')],
  ['a desk toy', ring('.desk-icons .toy:focus-visible'), 'var(--desk)'],
  ['a desk icon', ring('.desk-icon:focus-visible'), 'var(--desk)'],
  ['a taped photo', ring('.stick:focus-visible'), 'var(--desk)'],
  ['a footer link', ring('.foot a:focus-visible'), face('.foot')],
  ['the alarm link', ring('.see-alarm:focus-visible'), 'var(--desk)'],
  ['the Google button', ring('.google:focus-visible'), 'var(--desk)'],
  ['start on a laptop', ring('.taskbar .start:focus-visible', laptop), 'var(--pink)'],
  ['home on a laptop', ring('.taskbar .glossy:focus-visible', laptop), face('.taskbar .join-now', laptop)],
];

for (const mode of MODES) {
  test(`John 2026-12-26: in ${mode} mode every word keeps 4.5 to 1 and every focus ring 3 to 1 on what it sits on`, () => {
    const vars = palette(mode);
    const low = [];
    for (const [list, min] of [[WORDS, 4.5], [RINGS, 3]]) for (const [name, fore, back] of list) {
      assert.ok(fore && back, `${name} needs a colour and something behind it`);
      const got = Math.min(...faces(back, vars).map((f) => ratio(resolve(fore, vars), f)));
      if (got < min) low.push(`${name}: ${got.toFixed(2)}, want ${min}`);
    }
    assert.deepEqual(low, []);
  });
}

test('John 2026-12-26, "make the dark mode the dark blue like the original": every colour in dark mode is the one the site had before light mode came', () => {
  const [light, dark] = MODES.map(palette);
  const original = {'--sea': '#5F6DAE', '--peri': '#8C97C9', '--edge': '#4A5594', '--deep': '#2D3160', '--icy': '#ECE6E6', '--link': '#3F4B8C', '--pink': '#DE98A4', '--idle': '#C3C6DE', '--white': '#FFFAF1', '--desk': '#3D4677'};
  assert.deepEqual(Object.fromEntries(Object.keys(original).map((k) => [k, dark[k]])), original);
  for (const [name, now] of [['--page', '--white'], ['--words', '--ink'], ['--lit', '--white'], ['--label', '--deep'], ['--soft', '--edge'], ['--high', '--white'], ['--glow', '--deep'], ['--glow-to', '--edge'], ['--name', '--white']]) assert.deepEqual(resolve(dark[name], dark), resolve(dark[now], dark), name);
  assert.ok(ratio(resolve(light['--desk'], light), resolve(dark['--desk'], dark)) >= 5, 'nobody can miss the desk changing');
});

test('John 2026-12-26: the two modes are one set of colour names with two sets of values, and form fields and scrollbars follow', () => {
  const [light, dark] = [declared(':root'), declared(':root[data-mode=dark]')];
  assert.deepEqual(Object.keys(dark).filter((k) => !(k in light)), [], 'dark only gives new values to names light already has');
  assert.deepEqual([light['color-scheme'], dark['color-scheme']], ['light', undefined], 'the windows are cream in both modes, so fields and scrollbars stay light');
  assert.doesNotMatch(css, /prefers-color-scheme/, 'everybody starts light, whatever their device says');
});

const head = ({ saved, blocked = false, later = false } = {}) => {
  const root = node({ clientWidth: 1440, clientHeight: 900 });
  const meta = { content: 'light one', dataset: { dark: 'dark one' } };
  const store = {};
  if (saved !== undefined) store['heybelfy-mode'] = saved;
  const on = {};
  const world = { matchMedia: () => ({ matches: false }), addEventListener(type, fn) { on[type] = fn; }, document: { documentElement: root, querySelector: (q) => (q === '.mode-switch' ? null : meta) } };
  Object.defineProperty(world, 'localStorage', { get() { if (blocked) throw new Error('blocked'); return { getItem: (k) => store[k] ?? null, setItem(k, v) { store[k] = v; } }; } });
  vm.runInNewContext(read('pin.js'), world);
  return later ? { on, store, mode: () => root.dataset.mode } : { mode: root.dataset.mode, bar: meta.content };
};

test('John 2026-12-26: going back to a page, or picking a mode in another tab, shows the pick here too', () => {
  const tab = head({ saved: 'light', later: true });
  tab.store['heybelfy-mode'] = 'dark';
  tab.on.pageshow({ persisted: false });
  assert.equal(tab.mode(), 'light', 'a fresh page already read it');
  tab.on.pageshow({ persisted: true });
  assert.equal(tab.mode(), 'dark', 'the back button');
  tab.store['heybelfy-mode'] = 'light';
  tab.on.storage();
  assert.equal(tab.mode(), 'light', 'another tab');
});

test('John 2026-12-26: a printed page is always light, and the fake scrollbar never covers the small print', () => {
  const screen = blocks(css, '@media screen').join('\n');
  assert.match(screen, /^:root\[data-mode=dark\]\{/m, 'the dark colours are for screens only');
  assert.equal(declared('.legal .window-body::after', blocks(css, '@media print').join('\n')).display, 'none');
});

test('John 2026-12-26: with high contrast colours the switch keeps an edge, and its picked side stands out', () => {
  const strong = blocks(css, '@media (forced-colors:active)').join('\n');
  assert.equal(declared('.mode-switch', strong).border, '2px solid');
  assert.deepEqual([declared('.mode-switch::before', strong)['forced-color-adjust'], declared('.mode-switch::before', strong).background], ['none', 'Highlight']);
});

test('John 2026-12-26: everybody starts in light mode, and a saved pick is on the page before anything is drawn', () => {
  assert.deepEqual(head(), { mode: 'light', bar: 'light one' });
  assert.deepEqual(head({ saved: 'light' }), { mode: 'light', bar: 'light one' });
  assert.deepEqual(head({ saved: 'dark' }), { mode: 'dark', bar: 'dark one' });
});

test('John 2026-12-26: a junk note or blocked storage means light', () => {
  for (const saved of ['', 'DARK', 'true', 'null', '{"mode":"dark"}', '__proto__']) assert.equal(head({ saved }).mode, 'light', saved);
  assert.deepEqual(head({ blocked: true }), { mode: 'light', bar: 'light one' });
});

test('John 2026-12-26: all three pages load the head script before the styles, and carry the bar colour of both modes, each one the desk colour', () => {
  for (const [name, text] of Object.entries(pages)) {
    const top = text.slice(0, text.indexOf('</head>'));
    assert.ok(top.includes('<script src="pin.js"></script>'), `${name} has the head script, not deferred`);
    const at = ['name="theme-color"', 'src="pin.js"', 'rel="stylesheet"'].map((bit) => top.indexOf(bit));
    assert.deepEqual(at, [...at].sort((a, b) => a - b), `${name}: the colour, then the script, then the styles`);
    const [, light, dark] = top.match(/<meta name="theme-color" content="(#\w{6})" data-dark="(#\w{6})">/);
    assert.deepEqual([light, dark], MODES.map((mode) => palette(mode)['--desk']), name);
  }
});

const press = (options = {}) => {
  const attrs = {};
  const knob = node({ hidden: true, setAttribute(k, v) { attrs[k] = v; } });
  const page = boot({ ...options, pieces: { '.mode-switch': knob } });
  return { ...page, knob, attrs, mode: () => page.docEl.dataset.mode };
};

test('John 2026-12-26: the switch turns the mode there and back, names what the next tap gives, and remembers it', () => {
  const p = press();
  assert.equal(p.knob.hidden, false, 'it shows once it can work');
  assert.deepEqual([p.mode(), p.attrs['aria-label'], p.storage['heybelfy-mode']], ['light', 'dark mode', undefined], 'nothing is saved until you pick');
  p.knob.fire('click');
  assert.deepEqual([p.mode(), p.attrs['aria-label'], p.storage['heybelfy-mode']], ['dark', 'light mode', 'dark']);
  p.knob.fire('click');
  assert.deepEqual([p.mode(), p.attrs['aria-label'], p.storage['heybelfy-mode']], ['light', 'dark mode', 'light']);
});

test('John 2026-12-26: a saved dark page starts with a switch that says light mode, and with storage blocked the switch still works', () => {
  assert.equal(press({ storage: { 'heybelfy-mode': 'dark' } }).attrs['aria-label'], 'light mode');
  const p = press({ brokenStorage: true });
  assert.equal(p.attrs['aria-label'], 'dark mode');
  p.knob.fire('click');
  assert.deepEqual([p.mode(), p.attrs['aria-label']], ['dark', 'light mode']);
});

test('John 2026-12-26: the switch is one real button at the top right, last in the bar, with a sun at one end, a moon at the other and a word that says what a tap gives you, and it stays hidden without JavaScript', () => {
  const nav = html.match(/<header class="nav">[\s\S]*?<\/header>/)[0];
  assert.equal(html.match(/class="[^"]*mode-switch/g).length, 1);
  const all = nav.match(/<button class="mode-switch"[\s\S]*?<\/button>\s*<\/header>/)?.[0] ?? '';
  assert.match(all, /^<button class="mode-switch" type="button" aria-label="dark mode" hidden>/);
  assert.deepEqual([...all.matchAll(/<svg class="(\w+)"[^>]*aria-hidden="true"/g)].map((m) => m[1]), ['sun', 'moon']);
  assert.deepEqual([...all.matchAll(/<span class="([\w-]+)">([^<]+)<\/span>/g)].map((m) => m.slice(1)), [['to-dark', 'dark mode'], ['to-light', 'light mode']]);
  assert.equal(declared('.mode-switch[hidden]').display, 'none');
});

test('John 2026-12-26: the switch is as tall as a pill, 44px tall on phones where the word goes away, and its knob slides in .2s only when motion is fine', () => {
  assert.equal(declaredAt('.mode-switch', 60).height, declared('.glossy').height);
  assert.equal(declaredAt('.mode-switch', 20).height, '2.75rem');
  assert.equal(declaredAt('.mode-switch span', 20).display, 'none');
  assert.equal(declared('.mode-switch::before', motion).transition, 'translate .2s ease-out');
  assert.equal(rulesIn(css.replace(motion, '')).some((r) => r.sels.some((s) => s.includes('mode-switch')) && 'transition' in r.decls), false, 'with reduced motion it just jumps');
  assert.notEqual(declared('[data-mode=dark] .mode-switch::before').translate, undefined, 'the knob goes to the other end');
});

test('John 2026-12-27: on a small laptop the switch takes the empty top right corner, in the same row as the logo, a little closer to the edge so it clears the welcome window', () => {
  const small = blocks(css, '@media (min-width:80rem) and (max-width:89.99rem) and (min-height:35rem)').join('\n');
  assert.deepEqual(declared('.mode-switch', small), { 'margin-right': '-.5rem' });
});

test('John 2026-12-26: the privacy page counts three small notes and says what the new one is for', () => {
  assert.match(privacy, /Your browser saves three small notes for you, listed below\./);
  const notes = [...privacy.matchAll(/<li><code>(heybelfy-\w+)<\/code>: ([^<]+)<\/li>/g)];
  assert.deepEqual(notes.map((m) => m[1]), ['heybelfy-joined', 'heybelfy-sound', 'heybelfy-mode']);
  assert.match(notes[2][2], /light or dark/);
  assert.match(privacy, /Last updated: <time datetime="2026-12-26">December 26, 2026<\/time>/);
});

test('John 2026-12-26: if the small mode script never arrives, the rest of the page still works and the switch stays hidden', () => {
  assert.equal(press({ lostPin: true }).knob.hidden, true);
});
