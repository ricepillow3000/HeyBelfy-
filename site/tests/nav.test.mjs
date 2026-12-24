import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, offDesk } from './source.mjs';
import { declared, declaredAt } from './css.mjs';
import { table } from '../sound.js';

const header = html.match(/<header class="nav"[\s\S]*?<\/header>/)?.[0] ?? '';
const px = (v) => (v?.endsWith('rem') ? parseFloat(v) * 16 : parseFloat(v));

test('a minimal top bar sits above the page: the wordmark at the left, three plain links, then one join button', () => {
  assert.ok(header, 'a <header class="nav">');
  assert.ok(html.indexOf('<header class="nav"') < html.indexOf('<main'), 'the bar comes before the main part');
  const links = [...header.matchAll(/<a\b([^>]*)>([\s\S]*?)<\/a>/g)].map((m) => ({ attrs: m[1], text: m[2].replace(/<[^>]+>/g, '').trim() }));
  assert.deepEqual(links.map((l) => l.text), ['', 'what she does', "john's note", 'updates', 'join']);
  assert.deepEqual(links.map((l) => l.attrs.match(/href="([^"]+)"/)[1]), ['#top', '#meet', '#founder', '#updates', '#email']);
  assert.match(links[0].attrs, /class="wordmark"/);
  assert.match(links[0].attrs, /aria-label="heybelfy, back to the top"/, 'the picture-only link has a name');
  assert.match(header, /<nav class="nav-links" aria-label="Sections">/);
});

test('every link in the bar points at a part of the page that exists', () => {
  for (const [, id] of header.matchAll(/href="#([^"]+)"/g)) assert.match(html, new RegExp(`\\sid="${id}"`), `#${id}`);
});

test('the join in the bar is a pill like every other button, and the page has exactly these pill kinds', () => {
  assert.match(header, /<a class="glossy nav-join" href="#email"><i class="pill-shine" aria-hidden="true"><\/i>join<\/a>/);
  const kinds = new Set([...html.matchAll(/class="glossy ([^"]*)"/g)].map((m) => m[1].split(/\s+/).filter((c) => c !== 'button').join(' ')));
  assert.deepEqual([...kinds].sort(), ['button-main', 'join-now', 'nav-join', 'play', 'ring-btn', 'song', 'start']);
});

test('John 2026-12-23, "make the logo more prominent": the bar uses the bubble letter wordmark as a navy, white and blue sticker with a pink shine, with no seal on it, and the page keeps one Belfy', () => {
  const mark = header.match(/<svg class="bubble-word"[\s\S]*?<\/svg>/)?.[0] ?? '';
  assert.equal((mark.match(/<path class="glyph"/g) || []).length, 8, 'h e y b e l f y');
  assert.match(mark, /aria-hidden="true"/);
  assert.doesNotMatch(mark, /<circle|<ellipse|<image/, 'no seal head on the wordmark');
  assert.deepEqual([...new Set([...mark.matchAll(/(?:stroke|fill)="(#[0-9A-Fa-f]{6})"/g)].map((m) => m[1].toUpperCase()))].sort(), ['#141C33', '#6086F2', '#FF9DB8', '#FFFFFF']);
  assert.equal((mark.match(/<use href="#letters"/g) || []).length, 3, 'the one set of letters, drawn as navy, white and blue layers');
  assert.ok(px(declared('.bubble-word', offDesk).height) <= 48, 'big, but it still fits the 44px bar row on a phone');
});

test('the bar is calm: not sticky, the ice face with a crisp 1px deep line under it, and taps are 44px', () => {
  const nav = declared('.nav', offDesk);
  assert.notEqual(nav.position, 'fixed');
  assert.notEqual(nav.position, 'sticky');
  assert.equal(nav['border-bottom'], '2px solid var(--deep)', 'a 2px line like every window edge');
  assert.equal(nav.background, 'var(--icy)', 'John 2026-12-22, replicate nostalgiasoup: phones, tablets and short laptops keep the bar, the laptop desk folds it away');
  for (const sel of ['.nav-links a', '.wordmark', '.bevel']) assert.ok(px(declared(sel)['min-height']) >= 44, `${sel} is a 44px tap`);
  assert.equal(declared('.nav-links a')['min-width'], '2.75rem');
});

test('on a phone only the updates link stays beside the wordmark, the top join waits for the laptop, on a laptop they all show', () => {
  assert.equal(declaredAt('.nav-links a:not([href="#updates"])', 23.4).display, 'none');
  assert.notEqual(declaredAt('.nav-links', 23.4).display, 'none');
  assert.notEqual(declaredAt('.nav-links', 64).display, 'none');
  assert.equal(declaredAt('.nav-links', 90).display, 'none', 'John 2026-12-22, replicate nostalgiasoup: on the laptop desk the desktop icons take the two links');
  assert.equal(declaredAt('.nav-join', 23.4).display, 'none', 'the join in the taskbar stays in thumb reach');
  assert.notEqual(declaredAt('.nav-join', 90).display, 'none');
});

test('link text meets 4.5 to 1: link blue on the light frame, and the link under the pointer is underlined', () => {
  assert.equal(declared('a').color, 'var(--link)', 'John 2026-12-23: links are #3A46C4');
  assert.equal(declared('.nav-links a').color, undefined, 'the bar links add nothing of their own to it');
  assert.match(css, /@media \(hover:hover\)\{[^]*\.nav-links a:hover\{[^}]*text-decoration:underline/);
});

test('a click on a bar link plays the click sound', () => {
  const row = table.find(([ev, sel]) => ev === 'click' && sel === 'a[href], .button');
  assert.equal(row[2], 'tap');
});
