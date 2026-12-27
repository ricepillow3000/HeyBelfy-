import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css, motion, outsideMedia, blocks } from './source.mjs';
import { declared } from './css.mjs';
import { boot, node } from './boot.mjs';
import { flat } from './colour.mjs';

const menu = html.match(/<div class="start-menu" id="start-menu"[\s\S]*?<\/div>/)[0];
const rows = [...menu.matchAll(/<li( class="etched")?><a( class="task")? href="#([\w-]+)"><img src="img\/(menu-[\w-]+)\.svg" width="24" height="24" alt="" decoding="async"><span>(.+?)<\/span><\/a><\/li>/g)]
  .map(([, line, task, id, art, label]) => ({ line: !!line, task: !!task, id, art, letter: label.match(/<u>(\w)<\/u>/)?.[1], words: label.replace(/<\/?u>/g, '') }));
const drawn = (name) => readFileSync(new URL(`../img/${name}.svg`, import.meta.url), 'utf8');
const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');

const menuBoot = ({ laptop = true } = {}) => {
  const attrs = {};
  const heading = node({ closest: () => null, focus() {} });
  const start = node({ focused: 0, focus() { this.focused++; }, setAttribute: (k, v) => { attrs[k] = String(v); } });
  const picks = [];
  const underlined = [...'upfswhan'].map((letter) => ({ textContent: letter, closest: () => ({ click: () => picks.push(letter) }) }));
  const panel = node({ hidden: true, querySelectorAll: (sel) => (sel === 'u' ? underlined : []) });
  const email = node();
  const env = boot({ extra: { matchMedia: (query) => ({ matches: laptop || !query.includes('min-width'), addEventListener() {} }) }, pieces: { '.start': start, '#email': email, '#start-menu': panel, '#fix': node({ closest: () => heading, querySelector: () => heading }) } });
  const link = { hash: '#fix', closest: (sel) => (sel === '.start-menu' ? {} : null) };
  const click = (find) => env.windowEvents.click.forEach((fn) => fn({ preventDefault() {}, target: { closest: find } }));
  const press = (key, e = {}) => env.windowEvents.keydown.forEach((fn) => fn({ key, target: { closest: () => null }, preventDefault() {}, ...e }));
  return { attrs, start, panel, picks, click, press, link, email };
};

test('John 2026-12-27, "make it look exactly like that": one row, a line, the parts of the page, a line, then the notes, in the words we already use', () => {
  assert.deepEqual(rows.map((r) => r.words), ['updates', 'the problem', 'the fix', 'so far', 'what she does', 'who it&#39;s for', 'the ask', 'notes']);
  assert.deepEqual(rows.map((r) => r.id), ['updates', 'problem', 'fix', 'so-far', 'alarm', 'who', 'ask', 'notes']);
  assert.deepEqual(rows.filter((r) => r.line).map((r) => r.id), ['problem', 'notes']);
  assert.deepEqual(rows.filter((r) => !r.task).map((r) => r.id), ['updates', 'alarm']);
  for (const { id } of rows) assert.ok(html.includes(`id="${id}"`), `#${id} is on the page`);
  assert.equal(menu.match(/<a /g).length, rows.length);
});

test('the blue strip up the side says Windows98 for eyes only', () => {
  assert.match(menu, /hidden>\s*<span aria-hidden="true"><b>Windows<\/b>98<\/span>\s*<ul>/);
  assert.match(declared('.start-menu>span').background, /^#00207C url\(img\/menu-strip\.svg\) 0 0\/4px /);
  assert.equal(declared('.start-menu>span').color, '#fff');
});

test('every row has its own little 24 by 24 pixel picture', () => {
  const art = rows.map((r) => drawn(r.art));
  assert.equal(new Set(art).size, 8);
  for (const [i, svg] of art.entries()) {
    assert.match(svg, /^<svg xmlns="http:\/\/www\.w3\.org\/2000\/svg" viewBox="0 0 24 24" shape-rendering="crispEdges">/);
    assert.ok(new Set(svg.match(/fill="#\w{6}"/g)).size >= 4, `${rows[i].art} has some color`);
    assert.ok(svg.length < 9000, `${rows[i].art} is ${svg.length}`);
  }
});

test('the menu is glued to the left edge and stands right on the bar', () => {
  const look = declared('.start-menu', outsideMedia);
  assert.deepEqual([look.left, look.bottom, look.background, look['box-shadow']], ['0', 'var(--bar)', 'var(--icy)', 'var(--bevel)']);
  assert.equal(look['max-height'], 'calc(100dvh - var(--bar))');
  assert.equal(declared('.start-menu ul', outsideMedia)['overflow-y'], 'auto', 'on a very short screen the rows scroll and the blue strip stays');
  for (const block of blocks(css, '@media')) assert.equal(declared('.start-menu', block).left, undefined, 'no screen size moves it');
  assert.equal(declared('.start-menu', desk)['min-width'], '10.5rem', '168px wide like the one he likes');
});

test('rows are 44px tall with 14px words for thumbs, and 36px with 11px words on a laptop', () => {
  const thumb = declared('.start-menu a', outsideMedia);
  assert.deepEqual([thumb['min-height'], thumb['font-size']], ['2.75rem', '.875rem']);
  const laptop = declared('.start-menu a', desk);
  assert.deepEqual([laptop['min-height'], laptop['font-size']], ['2.25rem', '.6875rem']);
});

test('the row you point at or tab to turns Win98 navy with white words, and the window you are in is bold', () => {
  for (const sel of ['.start-menu a:hover', '.start-menu a:focus-visible']) {
    assert.deepEqual([declared(sel).color, declared(sel).background], ['#fff', '#000080'], sel);
  }
  assert.deepEqual(declared('.start-menu a[aria-current=true]', desk), { 'font-weight': '700', 'font-family': 'var(--sans)' }, 'a font with a real bold, so the letters stay crisp');
  assert.equal(declared('.start-menu a[aria-current=true]', outsideMedia)['font-weight'], undefined, 'on a phone notes is always the front window, so bold there would only look random');
});

test('start stays pushed in while the menu is open: gray on the top and left, white on the bottom and right', () => {
  assert.equal(flat(declared('.start[aria-expanded=true]')['box-shadow']), 'inset 2px 2px #808080,inset -2px -2px #FFFFFF');
});

test('the menu slides up out of the bar in 400ms and back down the same way, and not at all with reduced motion', () => {
  assert.deepEqual(declared('.start-menu', motion), { transition: '.4s cubic-bezier(.37,0,.63,1)', 'transition-property': 'translate,clip-path,visibility' });
  assert.deepEqual(declared('.start-menu[hidden]', outsideMedia), { translate: '0 100%', 'clip-path': 'inset(0 0 100%)', visibility: 'hidden' });
  assert.equal(declared('.start-menu', outsideMedia)['clip-path'], 'inset(0)', 'both ends are an inset, so the clip slides too and never spills over the bar');
  assert.equal(declared('.start-menu', outsideMedia).transition, undefined);
  assert.equal(declared('.start-menu:not([hidden])', motion).animation, undefined);
});

test('clicking somewhere else leaves the menu open, clicking start again closes it, and a closing menu is out of reach at once', () => {
  const m = menuBoot();
  m.start.fire('click');
  assert.deepEqual([m.panel.hidden, m.panel.inert, m.attrs['aria-expanded']], [false, false, 'true']);
  m.click(() => null);
  assert.equal(m.panel.hidden, false);
  m.start.fire('focusout', { relatedTarget: { closest: (sel) => (sel.includes(':active') ? {} : null) } });
  assert.equal(m.panel.hidden, false, 'clicking into the email box keeps it open too');
  m.start.fire('click');
  assert.deepEqual([m.panel.hidden, m.panel.inert, m.attrs['aria-expanded']], [true, true, 'false']);
});

test('picking a row closes the menu, and so does Escape or tabbing away', () => {
  const m = menuBoot();
  m.start.fire('click');
  m.click((sel) => (sel === 'a[href^="#"]' ? m.link : null));
  assert.equal(m.panel.hidden, true);
  m.start.fire('click');
  m.press('Escape');
  assert.deepEqual([m.panel.hidden, m.start.focused], [true, 1]);
  m.start.fire('click');
  m.panel.fire('focusout', { relatedTarget: { closest: () => null } });
  assert.equal(m.panel.hidden, true);
});

test('each underlined letter is different and really picks its row, but only while the menu is open and nobody is typing', () => {
  assert.deepEqual(rows.map((r) => r.letter), [...'upfswhan']);
  const m = menuBoot();
  m.press('f');
  assert.deepEqual(m.picks, [], 'closed');
  m.start.fire('click');
  m.press('f', { target: { closest: (sel) => (sel.includes('input') ? {} : null) } });
  m.press('f', { ctrlKey: true });
  m.press('x');
  assert.deepEqual(m.picks, [], 'typing, a shortcut, or no such letter');
  m.press('f');
  m.press('N');
  assert.deepEqual(m.picks, ['f', 'n']);
});

test('John 2026-12-27, "make it more saturated, more darker, exactly how Nostalgia is": the flag uses four strong colors and mostly black', () => {
  const area = Object.fromEntries([...drawn('bar-start').matchAll(/fill="(#\w{6})" d="([^"]+)"/g)].map(([, ink, d]) => [ink, [...d.matchAll(/h(\d+)v1/g)].reduce((n, m) => n + +m[1], 0)]));
  assert.deepEqual(Object.keys(area).sort(), ['#000000', '#0049F8', '#76F23A', '#EE3D1F', '#FFF843']);
  const { '#000000': black, ...panes } = area;
  assert.ok(black > 2 * Object.values(panes).reduce((a, b) => a + b, 0), `${black} black squares`);
  assert.ok(black >= 110, `${black} black squares, theirs has 124`);
  const across = new Set([...drawn('bar-start').matchAll(/M(\d+) \d+h(\d+)v1/g)].flatMap(([, x, w]) => Array.from({ length: +w }, (_, i) => +x + i)));
  assert.equal(across.size, 16, 'no empty stripe between loose dots and the flag, the streaks run right into it like theirs');
});

test('on a phone the open menu steps aside when you tap the email box, so it never hides what you type or the join button; on the laptop it stays open', () => {
  for (const laptop of [false, true]) {
    const m = menuBoot({ laptop });
    m.start.fire('click');
    m.email.fire('focus', {});
    assert.equal(m.panel.hidden, !laptop, laptop ? 'laptop' : 'phone');
  }
});

test('Escape while typing your email closes the menu but leaves you in the box, and a key with no name breaks nothing', () => {
  const m = menuBoot();
  m.start.fire('click');
  assert.doesNotThrow(() => m.press(undefined));
  assert.equal(m.panel.hidden, false);
  m.press('Escape', { target: { closest: (sel) => (sel.includes('input') ? {} : null) } });
  assert.deepEqual([m.panel.hidden, m.start.focused], [true, 0]);
});

test('with a photo open over the Start menu, Escape closes only the photo', () => {
  const m = menuBoot();
  m.start.fire('click');
  m.press('Escape', { target: { closest: (sel) => (sel.includes('.photo') ? {} : null) } });
  assert.equal(m.panel.hidden, false);
  m.press('Escape');
  assert.equal(m.panel.hidden, true);
});

test('with scripts off the Start menu still opens, and the buttons that need scripts are not shown', () => {
  const off = blocks(css, '@media (scripting:none)').join('\n');
  const menuRule = declared('.taskbar:focus-within .start-menu[hidden]', off);
  assert.deepEqual([menuRule.visibility, menuRule.translate, menuRule['clip-path']], ['visible', 'none', 'inset(0)']);
  for (const sel of ['.desk-icons .toy', '.ring-btn', '.mode-switch']) assert.equal(declared(sel, off).display, 'none', sel);
});
