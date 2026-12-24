import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css } from './source.mjs';
import { declared } from './css.mjs';
import { boot, node } from './boot.mjs';

const menuBoot = () => {
  const attrs = {};
  const start = node({ focused: 0, focus() { this.focused++; }, setAttribute: (k, v) => { attrs[k] = String(v); } });
  const menu = node({ hidden: true });
  const heading = node({ focusedWith: [], closest: () => null, focus(o) { this.focusedWith.push(o); menu.fire('focusout', { relatedTarget: this }); } });
  const target = node({ closest: () => heading, querySelector: () => heading });
  const env = boot({ pieces: { '.start': start, '#start-menu': menu, '#about': target } });
  const click = (...wears) => env.windowEvents.click[0]({ target: { closest: (sel) => (sel.split(',').some((part) => wears.includes(part.trim())) ? {} : null) } });
  const press = (key, where = {}) => env.windowEvents.keydown[0]({ key, target: where });
  const link = { hash: '#about', closest: (part) => (part === '.start-menu' ? {} : null) };
  const pick = () => env.windowEvents.click[0]({ preventDefault() {}, target: { closest: (sel) => (sel === 'a[href^="#"]' || sel === '.start, .start-menu' ? link : null) } });
  return { start, menu, attrs, click, press, pick, heading, env };
};

const synced = (m, why) => assert.equal(m.attrs['aria-expanded'], String(!m.menu.hidden), `aria-expanded matches the menu ${why}`);

test('the start button opens a menu of the sections and closes it again, and says so for screen readers', () => {
  const m = menuBoot();
  m.start.fire('click');
  assert.equal(m.menu.hidden, false);
  synced(m, 'when opened');
  m.start.fire('click');
  assert.equal(m.menu.hidden, true);
  synced(m, 'when closed by start');
});

test('Escape closes the open menu and hands focus back to start, and does nothing at all when the menu is closed, so the email box keeps its focus', () => {
  const m = menuBoot();
  m.press('Escape', { closest: () => ({}) });
  assert.equal(m.start.focused, 0, 'a closed menu never steals focus');
  assert.equal(m.attrs['aria-expanded'], undefined, 'and changes nothing');
  m.start.fire('click');
  m.press('Escape');
  assert.equal(m.menu.hidden, true);
  assert.equal(m.start.focused, 1, 'focus goes back to the start button');
  synced(m, 'after Escape');
});

test('picking a link closes the menu, keeps aria-expanded in step, and puts focus on the heading it jumps to', () => {
  const m = menuBoot();
  m.start.fire('click');
  m.pick();
  assert.equal(m.menu.hidden, true);
  synced(m, 'after a pick');
  assert.equal(m.heading.tabIndex, -1, 'a heading can take focus');
  assert.equal(JSON.stringify(m.heading.focusedWith), '[{"preventScroll":true}]', 'focus lands on the heading without a second scroll');
  assert.equal(m.start.focused, 0, 'focus does not go back to start');
});

test('a click elsewhere closes the menu and keeps aria-expanded in step, a click inside leaves it open, other keys leave it alone', () => {
  const m = menuBoot();
  for (const place of ['main', 'footer', 'nav', 'body']) {
    m.start.fire('click');
    m.click(place);
    assert.equal(m.menu.hidden, true, `a click inside ${place} closes it`);
    synced(m, `after a click inside ${place}`);
  }
  m.start.fire('click');
  m.click();
  assert.equal(m.menu.hidden, true);
  synced(m, 'after an outside click');
  m.start.fire('click');
  m.click('.start-menu');
  assert.equal(m.menu.hidden, false);
  synced(m, 'after an inside click');
  m.click('.start');
  assert.equal(m.menu.hidden, false, 'a click on start is left to the start button, which toggles');
  m.press('a');
  assert.equal(m.menu.hidden, false);
});

test('tabbing out of the open menu closes it, from the menu or from start, but moving between start and the menu keeps it open', () => {
  const m = menuBoot();
  const elsewhere = { closest: () => null };
  const inside = { closest: (sel) => (sel.includes('.start-menu') ? {} : null) };
  for (const from of [m.menu, m.start]) {
    m.start.fire('click');
    from.fire('focusout', { relatedTarget: inside });
    assert.equal(m.menu.hidden, false, 'focus moving within start and the menu keeps it open');
    from.fire('focusout', { relatedTarget: null });
    assert.equal(m.menu.hidden, false, 'focus leaving the page window keeps it open');
    from.fire('focusout', { relatedTarget: elsewhere });
    assert.equal(m.menu.hidden, true, 'focus landing on anything else closes it');
    synced(m, 'after tabbing out');
  }
  m.start.focused = 0;
  m.start.fire('focusout', { relatedTarget: elsewhere });
  assert.equal(m.start.focused, 0, 'closing by tab never pulls focus back to start');
});

const bar = html.match(/<nav class="taskbar"[\s\S]*?<\/nav>/)[0];

test('the menu sits right after the start button, so Tab walks straight into it when it is open, and nothing focusable sits between them', () => {
  const afterStart = bar.slice(bar.indexOf('</button>') + '</button>'.length).trimStart();
  assert.match(afterStart, /^<div class="start-menu" id="start-menu" role="group"[^>]*hidden>/);
  assert.match(html, /<button class="glossy start" type="button" aria-expanded="false" aria-controls="start-menu">/);
});

test('the menu lists the four parts with their plain names, and each one points at a real heading on the page', () => {
  const menu = html.match(/<div class="start-menu" id="start-menu"[^>]*hidden>[\s\S]*?<\/ul>/)[0];
  const links = [...menu.matchAll(/<a class="bevel" href="#([\w-]+)">(?:<svg[\s\S]*?<\/svg>)?([^<]+)<\/a>/g)].map((m) => [m[1], m[2]]);
  assert.deepEqual(links.map((l) => l[1]), ['what she does', "john's note", 'updates', 'join the waitlist']);
  for (const [id] of links) {
    const at = html.search(new RegExp(`<(h[23]|section|article|input|dialog)[^>]* id="${id}"`));
    assert.ok(at > 0, `#${id} is on the page`);
    const target = html.slice(at).match(/^<(h[23]|section|article|dialog)/)?.[1] ?? html.slice(at, at + 30);
    if (target.startsWith('h') || target.startsWith('<input')) continue;
    if (id === 'founder') { assert.match(html.slice(at, at + 120), /aria-label="a note from john"/, 'the note has no heading, so the jump puts focus on the section itself, which has a name'); continue; }
    assert.match(html.slice(at).split(/<\/(?:article|section)>/)[0], /<h[123][^>]*id="[\w-]+"/, `#${id} holds a heading, so a jump has somewhere to put focus`);
  }
  assert.ok(links.some((l) => l[0] === 'founder'), 'the menu lands on the whole note, so its title bar is on screen and not cut off above the heading');
  assert.equal(links.length, 4);
});

test('on a phone the menu links are shown at full width and are not hidden by any phone rule', () => {
  const rules = [...css.matchAll(/(?:^|[{}])\s*([^{}@]+)\{([^{}]*\bdisplay:none[^{}]*)\}/g)].map((m) => m[1]);
  for (const sels of rules) for (const sel of sels.split(',')) assert.doesNotMatch(sel.trim(), /^\.(bevel|button|button-soft|glossy|start-menu)\b|start-menu a/, `${sel.trim()} must not hide menu links`);
  assert.match(declared('.start-menu a').width, /100%/);
});

test('the menu sits above the taskbar edge and the page, never over the taskbar buttons', () => {
  const m = declared('.start-menu');
  assert.ok(parseFloat(m['z-index']) > parseFloat(declared('.taskbar')['z-index']), 'above the taskbar layer');
  assert.equal(declared('.taskbar').height, 'var(--bar)');
  assert.equal(m.bottom, 'calc(var(--bar) + .25rem)', `its bottom edge (${m.bottom}) sits a quarter rem above the taskbar height (${declared('.taskbar').height})`);
});

test('the menu links are at least 44px tall and nothing squeezes them', () => {
  const link = declared('.start-menu a');
  assert.ok(parseFloat(link['min-height'] ?? declared('.bevel')['min-height']) >= 2.75, 'tall enough to tap');
  assert.equal(link.width, '100%');
});
