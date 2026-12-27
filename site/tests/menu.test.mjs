import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, blocks } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';
import { boot, node } from './boot.mjs';

const menuBoot = () => {
  const attrs = {};
  const start = node({ focused: 0, focus() { this.focused++; }, setAttribute: (k, v) => { attrs[k] = String(v); } });
  const menu = node({ hidden: true });
  const heading = node({ focusedWith: [], closest: () => null, focus(o) { this.focusedWith.push(o); menu.fire('focusout', { relatedTarget: this }); } });
  const target = node({ closest: () => heading, querySelector: () => heading });
  const env = boot({ pieces: { '.start': start, '#start-menu': menu, '#about': target } });
  const click = (...wears) => env.windowEvents.click[0]({ target: { closest: (sel) => (sel.split(',').some((part) => wears.includes(part.trim())) ? {} : null) } });
  const press = (key, where = { closest: () => null }) => env.windowEvents.keydown[0]({ key, target: where });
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

test('John 2026-12-27, like his favorite page: a click elsewhere leaves the menu open, only start, a pick, Escape or Tab shuts it, and aria-expanded stays in step', () => {
  const m = menuBoot();
  m.start.fire('click');
  for (const place of ['main', 'footer', 'nav', 'body', '.start-menu', '.start']) {
    m.click(place);
    assert.equal(m.menu.hidden, false, `a click inside ${place} leaves it open`);
    synced(m, `after a click inside ${place}`);
  }
  m.click();
  assert.equal(m.menu.hidden, false, 'so does a click on the bare page');
  for (const from of [m.start, m.menu]) {
    from.fire('focusout', { relatedTarget: { closest: (sel) => (sel.split(',').some((s) => s.trim() === ':active') ? {} : null) } });
    assert.equal(m.menu.hidden, false, 'and a click that moves focus into the email box');
  }
  m.press('a');
  assert.equal(m.menu.hidden, false, 'other keys leave it alone');
  m.start.fire('click');
  assert.equal(m.menu.hidden, true, 'start shuts it');
  synced(m, 'after start');
  for (const place of ['main', 'body']) {
    m.click(place);
    assert.equal(m.menu.hidden, true, 'and a click never opens it');
  }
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
  assert.match(html, /<button class="start" type="button" aria-expanded="false" aria-controls="start-menu">/);
});

const links = [...bar.match(/<div class="start-menu"[\s\S]*?<\/ul>/)[0].matchAll(/<a(?: class="task")? href="#([\w-]+)"><img [^>]+><span>(.+?)<\/span><\/a>/g)].map((m) => [m[1], m[2].replace(/<\/?u>/g, '')]);
const cuts = bar.match(/<li class="etched">/g).length;
const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
const at = (sel, w, h) => ({ ...declaredAt(sel, w / 16), ...(w >= 1280 && h >= 560 ? declared(sel, desk) : {}) });

test('the menu lists what she does, the updates and the six windows, and each one lands on a real heading or on the title bar with the same name', () => {
  assert.equal(links.length, 8);
  assert.equal(new Set(links.map((l) => l[0])).size, 8, 'no two links go to the same place');
  for (const [id, name] of links) {
    assert.equal(html.split(` id="${id}"`).length - 1, 1, `#${id} is on the page once`);
    if (html.includes(`<div class="window-bar" id="${id}"><span class="window-name">${name}</span>`)) continue;
    const at = html.search(new RegExp(`<(h[23]|section|article|dialog)[^>]* id="${id}"`));
    assert.ok(at > 0, `#${id} is a heading, a part with one, or the title bar called ${name}`);
    if (/^<h[23]/.test(html.slice(at))) continue;
    assert.match(html.slice(at).split(/<\/(?:article|section|dialog)>/)[0], /<h[123][^>]*id="[\w-]+"/, `#${id} holds a heading, so a jump has somewhere to put focus`);
  }
});

const px = (v) => (v.endsWith('rem') ? parseFloat(v) * 16 : parseFloat(v));

test('the whole menu can be reached on every screen, also a phone on its side: it fits above the taskbar, or it stops at the top of the screen and its rows scroll', () => {
  let scrolled = 0;
  for (const [w, h] of [[320, 568], [375, 667], [390, 844], [667, 375], [844, 390], [932, 430], [768, 1024], [1024, 600], [1280, 560], [1440, 900]]) {
    const list = at('.start-menu ul', w, h);
    const box = at('.start-menu', w, h);
    const cut = at('.start-menu .etched', w, h);
    const tall = links.length * px(at('.start-menu a', w, h)['min-height']) + cuts * (px(cut['margin-top']) + px(cut['padding-top']) + px(cut['border-top'].split(' ')[0])) + 2 * px(box.padding);
    assert.equal(tall, w >= 1280 && h >= 560 ? 310 : 374, `${w}x${h}: the height measured in Chrome`);
    const room = h - px(at(':root', w, h)['--bar']);
    const scrolls = box['max-height'] === 'calc(100dvh - var(--bar))' && box.display === 'flex' && box['align-items'] === undefined && list['overflow-y'] === 'auto';
    if (tall > room) scrolled++;
    assert.ok(tall <= room || scrolls, `${w}x${h}: a ${Math.round(tall)}px menu in ${room}px of room, so its first links are off the top of the screen`);
  }
  assert.equal(scrolled, 2, 'only the two shortest phones on their side need to scroll');
});

test('on a phone the menu links are shown at full width and are not hidden by any phone rule', () => {
  const rules = [...css.matchAll(/(?:^|[{}])\s*([^{}@]+)\{([^{}]*\bdisplay:none[^{}]*)\}/g)].map((m) => m[1]);
  for (const sels of rules) for (const sel of sels.split(',')) assert.doesNotMatch(sel.trim(), /^\.(bevel|button|button-soft|glossy|start-menu)\b|start-menu a/, `${sel.trim()} must not hide menu links`);
  for (const rem of [20, 23.4, 41.7]) {
    assert.equal(declaredAt('.start-menu a', rem).display, 'flex', 'a block level row fills its line, so the whole line can be tapped');
    assert.equal(declaredAt('.start-menu ul', rem).flex, '1', 'and the list fills the menu beside the blue strip');
    for (const sel of ['.start-menu a', '.start-menu li', '.start-menu ul']) for (const k of ['width', 'max-width', 'float', 'columns', 'grid-template-columns']) assert.equal(declaredAt(sel, rem)[k], undefined, `${sel} ${k} at ${rem}rem`);
  }
});

test('John 2026-12-27, glued to the left on top of the bar like his favorite page: the menu stands right on the taskbar with no gap, above the page, never over the taskbar buttons', () => {
  const m = declared('.start-menu');
  assert.ok(parseFloat(m['z-index']) > parseFloat(declared('.taskbar')['z-index']), 'above the taskbar layer');
  assert.equal(declared('.taskbar').height, 'var(--bar)');
  assert.equal(m.bottom, 'var(--bar)', `its bottom edge (${m.bottom}) is the taskbar height (${declared('.taskbar').height})`);
  for (const block of blocks(css, '@media')) assert.equal(declared('.start-menu', block).bottom, undefined, 'at every size');
});

test('the menu links are 44px tall on every phone and tablet, exactly 36px on the laptop desk (John 2026-12-27, "make it look exactly like that"), and nothing squeezes them', () => {
  for (const [w, h] of [[320, 568], [390, 844], [667, 375], [768, 1024], [1279, 900], [1440, 559]]) assert.equal(at('.start-menu a', w, h)['min-height'], '2.75rem', `${w}x${h}`);
  for (const [w, h] of [[1280, 560], [1440, 900]]) assert.equal(at('.start-menu a', w, h)['min-height'], '2.25rem', `${w}x${h}`);
  for (const r of rulesIn()) if (r.sels.some((s) => /^\.start-menu (?:a|\.task)/.test(s))) for (const k of ['height', 'max-height', 'scale', 'zoom']) assert.equal(r.decls[k], undefined, `${r.sels.join()} ${k}`);
});
