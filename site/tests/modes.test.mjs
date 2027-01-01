import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import vm from 'node:vm';
import { css, html, motion, offDesk, outsideMedia, blocks } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';
import { faces, lum, palette, ratio, resolve } from './colour.mjs';
import { boot, node } from './boot.mjs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const privacy = read('privacy.html');
const pages = { 'index.html': html, 'privacy.html': privacy, 'terms.html': read('terms.html'), 'confirm.html': read('confirm.html') };
const laptop = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
const MODES = ['light', 'dark'];

const words = (sel, text = outsideMedia) => declared(sel, text).color;
const face = (sel, text = outsideMedia) => declared(sel, text).background ?? declared(sel, text)['background-color'];
const long = (v) => v.replace(/^#(\w)(\w)(\w)$/, '#$1$1$2$2$3$3');
const drawing = (name) => [...new Set(read(`img/${name}.svg`).match(/#[0-9A-F]{6}/g))].sort((a, b) => lum(resolve(a)) - lum(resolve(b)));
const BUTTONS = ['join-round', 'join-square', 'ring-alarm', 'read-notes', 'song', 'play', 'bad-day', 'privacy', 'terms', 'licences'];
const veil = declared('.tile-ask .tile-body').background.match(/rgb\((\d+) (\d+) (\d+)\/(\.\d+)\)/).slice(1).map(Number);
const under = (spot) => `#${veil.slice(0, 3).map((c) => Math.round(c * veil[3] + spot * (1 - veil[3])).toString(16).padStart(2, '0')).join('')}`;
const askPhoto = `linear-gradient(${under(0)},${under(255)})`;

const WORDS = [
  ['the page', words('body'), face('body')],
  ['a link in a window', words('a'), face('.tile-body')],
  ['a link in the top bar', words('a'), face('.nav')],
  ['the hero in the welcome window', words('.welcome'), face('.welcome')],
  ['the hero on the welcome page', words('.welcome'), face('.welcome-page')],
  ['the small print in the welcome window', words('.hero .privacy'), face('.welcome-page')],
  ['an email', words('input'), face('input')],
  ['the email hint', words('input::placeholder'), face('input')],
  ['a joined note', words('.form-note[data-state=ok]'), face('.form-note[data-state=ok]')],
  ['an error note', words('.form-note[data-state=error]'), face('.form-note[data-state=error]')],
  ['a window', words('.window'), face('.window')],
  ['a caption', words('.caption'), face('.window')],
  ['the name on the blue bar', words('.window-name'), 'color-mix(in srgb,var(--glow-to) 80%,var(--glow))'],
  ['the bar buttons', words('.window-bar i'), face('.window-bar i')],
  ['a card', words('.tile'), face('.tile')],
  ['a card page', words('.tile'), face('.tile-body')],
  ['the soon line', words('.say .soon'), face('.tile-body')],
  ['the chat names', words('.chat dt'), face('.chat')],
  ['the chat lines about who has not heard', words('.chat .unheard'), face('.chat')],
  ['the chat', words('.tile'), face('.chat')],
  ...BUTTONS.map((name) => [`his drawing ${name}`, ...drawing(name)]),
  ['the words beside a step', words('.tile'), face('.tile-far .tile-body')],
  ['the notification', words('.reply'), '#FFFFFF'],
  ['the clock', drawing('clock')[0], face('.clock::before').match(/#\w{6}/)[0]],
  ['the ringing clock', drawing('clock')[0], 'var(--pink)'],
  ['the line under the phone', words('.alarm-say') ?? words('.tile'), face('.try')],
  ['the line beside the phone on a laptop', words('.alarm-say') ?? words('.tile'), face('.tile-body')],
  ['Continue with Google', words('.google'), drawing('google-box').at(-1)],
  ['a letter', words('.window'), face('.letter')],
  ['a quiet note tab', words('.note-tab'), face('.note-tab')],
  ['the picked note tab', words('.note-tab[aria-selected="true"]'), face('.note-tab')],
  ['the founder line', words('.founder span'), face('[role="tabpanel"]')],
  ['the founder name', words('.founder strong'), face('[role="tabpanel"]')],
  ['a button', words('.bevel'), face('.bevel')],
  ['the bottom bar', words('.taskbar'), face('.taskbar')],
  ['start, and home on the small pages', words('.start'), face('.taskbar')],
  ['the clock in the bar', words('.tray-clock'), face('.taskbar')],
  ['the footer', words('.foot'), face('.foot')],
  ['the made by hand line in the footer', words('.meta'), face('.foot')],
  ['made by john, mj and ritojit on the strip', words('.welcome'), face('.welcome')],
  ['made by john, mj and ritojit on the strip', words('.welcome'), face('.welcome')],
  ['a footer link', words('.credits a'), face('.foot')],
  ['a desk icon name', words('.desk-icon span'), 'var(--desk)'],
  ['a picked desk icon name', words('.desk-icon:is(:focus,.picked) span'), declared('.desk-icon:is(:focus,.picked) span').background],
  ['marked words', declared('::selection').color, declared('::selection').background],
];
const ring = (sel, text = offDesk) => declared(sel, text)['outline-color'] ?? declared(sel, text).outline?.match(/var\(--[\w-]+\)|#\w{3,6}/)?.[0];
const RINGS = [
  ['anything in a card', ring(':focus-visible'), face('.tile')],
  ['anything on a card page', ring(':focus-visible'), face('.tile-body')],
  ['start in the bottom bar', ring('.start:focus-visible'), face('.taskbar')],
  ['a little icon in the bottom bar', ring('.quick:focus-visible'), face('.taskbar')],
  ['the close button of a pop-up', ring('.photo .window-bar .bevel:focus-visible'), face('.window-bar')],
  ['the email box', ring('.hero input:focus-visible') ?? ring('input:focus-visible') ?? ring(':focus-visible'), face('.welcome-page')],
  ['his join button', ring('.hero .drawn:focus-visible') ?? ring('.drawn:focus-visible') ?? ring(':focus-visible'), face('.welcome-page')],
  ['his join button on the ask', ring('.tile-ask .drawn:focus-visible') ?? ring('.drawn:focus-visible') ?? ring(':focus-visible'), askPhoto],
  ['the top bar', ring(':focus-visible'), face('.nav')],
  ['the logo on a laptop desk', ring('.wordmark:focus-visible', laptop), 'var(--desk)'],
  ['a button', ring('.bevel:focus-visible'), face('.bevel')],
  ['the switch on a laptop', ring('.mode-switch:focus-visible', laptop), 'var(--desk)'],
  ['a note tab', ring('.note-tab:focus-visible'), face('.note-tab')],
  ['a sticker', ring('.gif:focus-visible'), face('.sheet')],
  ['a toy', ring('.toy:focus-visible'), face('.toys')],
  ['the alarm phone', ring('.alarm-phone:focus-visible') ?? ring(':focus-visible'), face('.try')],
  ['the alarm phone on a laptop', ring('.alarm-phone:focus-visible') ?? ring(':focus-visible'), face('.tile-body')],
  ['a desk toy', ring('.desk-icons .toy:focus-visible'), 'var(--desk)'],
  ['a desk icon', ring('.desk-icon:focus-visible'), 'var(--desk)'],
  ['a taped photo', ring('.stick:focus-visible'), 'var(--desk)'],
  ['a footer link', ring('.foot a:focus-visible'), face('.foot')],
  ['the licences drawer', ring('.foot summary:focus-visible'), face('.foot')],
  ['the how it works link', ring('.see-how:focus-visible') ?? ring(':focus-visible'), face('.welcome-page')],
  ['the Google button', ring('.google:focus-visible') ?? ring(':focus-visible'), face('.welcome-page')],
];

for (const mode of MODES) {
  test(`John 2026-12-26: in ${mode} mode every word keeps 4.5 to 1 and every focus ring 3 to 1 on what it sits on`, () => {
    const vars = palette(mode);
    const low = [];
    for (const [list, min] of [[WORDS, 4.5], [RINGS, 3]]) for (const [name, fore, back] of list) {
      assert.ok(fore && back, `${name} needs a colour and something behind it`);
      const got = Math.min(...faces(long(back), vars).map((f) => ratio(resolve(long(fore), vars), f)));
      if (got < min) low.push(`${name}: ${got.toFixed(2)}, want ${min}`);
    }
    assert.deepEqual(low, []);
  });
}

test('John 2026-12-26, "make the dark mode the dark blue like the original": the desk and his blues are the ones the site had before light mode came, and John 2026-12-27, "what Windows 98 dark mode looked like": the windows are a dark Win98 scheme in those blues, with cream words, and the title bars are the same in both', () => {
  const [light, dark] = MODES.map(palette);
  const original = {'--sea': '#5F6DAE', '--peri': '#8C97C9', '--edge': '#414B83', '--deep': '#2D3160', '--pink': '#DE98A4', '--white': '#FFFAF1', '--desk': '#3D4677'};
  assert.deepEqual(Object.fromEntries(Object.keys(original).map((k) => [k, dark[k]])), original);
  for (const [name, now] of [['--page', '--deep'], ['--words', '--white'], ['--lit', '--white'], ['--type', '--white'], ['--soft', '--label'], ['--high', '--peri'], ['--low', '--ink'], ['--strip', '--ink'], ['--mat', '--sea'], ['--under', '--desk'], ['--bar-face', '--icy'], ['--name', '--white']]) assert.deepEqual(resolve(dark[name], dark), resolve(dark[now], dark), name);
  assert.deepEqual(['--icy', '--field', '--label', '--link', '--mute'].map((k) => dark[k]), ['#4A5488', '#181C3C', '#C9CFEE', '#C6CEF8', '#FF8A80']);
  assert.ok(lum(resolve(dark['--field'], dark)) < lum(resolve(dark['--page'], dark)), 'the email box is sunk: a step darker than the paper');
  assert.deepEqual(resolve(light['--page'], light), resolve(light['--white'], light), 'light mode keeps its bright paper');
  for (const small of ['--words', '--label', '--soft', '--link']) assert.ok(ratio(resolve(dark[small], dark), resolve(dark['--page'], dark)) >= 4.5, `${small} reads on the dark paper`);
  for (const same of ['--glow', '--glow-to']) assert.equal(dark[same], light[same], same);
  for (const vars of [light, dark]) for (const small of ['--soft', '--link']) assert.ok(ratio(resolve(vars[small], vars), resolve(vars['--icy'], vars)) >= 4.5, `${small} reads on the window frame`);
  assert.ok(ratio(resolve(light['--desk'], light), resolve(dark['--desk'], dark)) >= 5, 'nobody can miss the desk changing');
});

test('John 2026-12-26: the two modes are one set of colour names with two sets of values, and form fields and scrollbars follow', () => {
  const [light, dark] = [declared(':root'), declared(':root[data-mode=dark]')];
  assert.deepEqual(Object.keys(dark).filter((k) => !(k in light)), [], 'dark only gives new values to names light already has');
  assert.deepEqual([light['color-scheme'], dark['color-scheme']], ['light', 'dark'], 'dark windows get dark fields and scrollbars');
  assert.doesNotMatch(css, /prefers-color-scheme/, 'everybody starts light, whatever their device says');
});

const head = ({ saved, blocked = false, later = false } = {}) => {
  const root = node({ clientWidth: 1440, clientHeight: 900 });
  const meta = { content: 'light one', dataset: { dark: 'dark one' } };
  const store = {};
  if (saved !== undefined) store['heybelfy-mode'] = saved;
  const on = {};
  const world = { devicePixelRatio: 1, matchMedia: () => ({ matches: false }), addEventListener(type, fn) { on[type] = fn; }, document: { documentElement: root, querySelector: (q) => (q === '.mode-switch' ? null : meta) } };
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

test('John 2026-12-26: with high contrast colours the switch keeps an edge, and its picked side stands out (John 2026-12-27: both are his crayon pictures now, and high contrast mode keeps pictures)', () => {
  const strong = blocks(css, '@media (forced-colors:active)').join('\n');
  for (const [part, name] of [['.mode-switch', 'box'], ['.mode-switch::before', 'knob']]) {
    assert.match(declared(part).background, new RegExp(`^url\\(img/switch-${name}\\.webp\\) 0 0/100% 100% no-repeat$`), `${part} is a picture, not a flat colour that high contrast mode wipes`);
  }
  assert.doesNotMatch(strong, /mode-switch|\.sun|\.moon|\.to-(?:dark|light)/, 'and nothing takes it away there');
  assert.doesNotMatch(css, /background-image:none/);
});

test('John 2026-12-27, "a colored crayon in look": the words, the box and the knob of the switch were measured in a browser at dark pen on near white paper, over 15 to 1, so a new picture has to be measured again', () => {
  const seen = Object.fromEntries(['box', 'knob', 'dark', 'light'].map((name) => [name, createHash('sha256').update(readFileSync(new URL(`../img/switch-${name}.webp`, import.meta.url))).digest('hex').slice(0, 12)]));
  assert.deepEqual(seen, { box: '26977bab333f', knob: 'cbd2e030f672', dark: '572dede94b83', light: '3b8b52288785' });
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

test('John 2026-12-26: the switch is one real button at the top right, last in the bar, with a sun at one end, a moon at the other and a word that says what a tap gives you, all in his crayon (2026-12-27), and it stays hidden without JavaScript', () => {
  const nav = html.match(/<header class="nav">[\s\S]*?<\/header>/)[0];
  assert.equal(html.match(/class="[^"]*mode-switch/g).length, 1);
  const all = nav.match(/<button class="mode-switch"[\s\S]*?<\/button>\s*<\/header>/)?.[0] ?? '';
  assert.match(all, /^<button class="mode-switch" type="button" aria-label="dark mode" hidden>/);
  assert.deepEqual([...all.matchAll(/<img class="([\w-]+)" src="img\/switch-(\w+)\.webp"[^>]* alt="">/g)].map((m) => m.slice(1)), [['sun', 'sun'], ['to-dark', 'dark'], ['to-light', 'light'], ['moon', 'moon']], 'four pictures with no name of their own, so a screen reader hears the button once');
  assert.deepEqual(['[data-mode=light] .to-light', '[data-mode=dark] .to-dark'].map((sel) => declared(sel).visibility), ['hidden', 'hidden'], 'only the word for the next tap shows');
  assert.equal(declared('.mode-switch[hidden]').display, 'none');
});

test('John 2026-12-26: the switch is 44px tall on every screen, the word goes away on phones, and its knob slides in .2s only when motion is fine', () => {
  for (const rem of [20, 60, 90]) assert.equal(declaredAt('.mode-switch', rem).height, '2.75rem', `${rem}rem`);
  for (const word of ['.to-dark', '.to-light']) assert.deepEqual([20, 60, 90].map((rem) => declaredAt(word, rem).display), ['none', undefined, undefined], word);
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
  assert.match(privacy, /Last updated: <time datetime="2026-12-28">December 28, 2026<\/time>/);
});

test('John 2026-12-26: if the small mode script never arrives, the rest of the page still works and the switch stays hidden', () => {
  assert.equal(press({ lostPin: true }).knob.hidden, true);
});

test('on a small laptop the switch is the short one, so it never sits on the corner of the welcome window', () => {
  const small = blocks(css, '@media (min-width:80rem) and (max-width:84rem)').join('\n');
  assert.match(small, /\.mode-switch\{--wide:5\.25rem;/);
  assert.match(small, /\.to-light,\.to-dark\{display:none\}/);
});
