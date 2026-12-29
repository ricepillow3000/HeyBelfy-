import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css, offDesk } from './source.mjs';
import { declared, declaredAt } from './css.mjs';
import { flat, palette, ratio, resolve } from './colour.mjs';
import { table } from '../sound.js';

const header = html.match(/<header class="nav"[\s\S]*?<\/header>/)?.[0] ?? '';
const file = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');
const px = (v) => (v?.endsWith('rem') ? parseFloat(v) * 16 : parseFloat(v));

test('John 2026-12-23: a minimal top bar sits above the page: the wordmark at the left, then two plain links, and "what she does" goes to her mornings because the page opens with the problem now', () => {
  assert.ok(header, 'a <header class="nav">');
  assert.ok(html.indexOf('<header class="nav"') < html.indexOf('<main'), 'the bar comes before the main part');
  const links = [...header.matchAll(/<a\b([^>]*)>([\s\S]*?)<\/a>/g)].map((m) => ({ attrs: m[1], text: (m[2].match(/ alt="([^"]*)"/)?.[1] ?? m[2]).trim(), art: m[2].match(/src="([^"]+)"/)?.[1] }));
  assert.deepEqual(links.map((l) => l.text), ['', 'what she does', 'our notes']);
  assert.deepEqual(links.map((l) => l.art), ['img/wordmark.svg', 'img/nav-does.svg', 'img/nav-notes.svg'], 'John 2026-12-28: replace the two header links with my handwriting');
  assert.deepEqual(links.map((l) => l.attrs.match(/href="([^"]+)"/)[1]), ['#top', '#alarm', '#founder']);
  assert.match(links[0].attrs, /class="wordmark"/);
  assert.match(links[0].attrs, /aria-label="heybelfy, back to the top"/, 'the picture-only link has a name');
  assert.match(header, /<nav class="nav-links" aria-label="Sections">/);
});

test('every link in the bar points at a part of the page that exists', () => {
  for (const [, id] of header.matchAll(/href="#([^"]+)"/g)) assert.match(html, new RegExp(`\\sid="${id}"`), `#${id}`);
});

test('John 2026-12-27: the page has exactly these drawn button kinds, and the small pages have only a yes and a back home, both Win98 bevels', () => {
  const kinds = (text, look) => [...new Set([...text.matchAll(new RegExp(`class="${look}(?: ([^"]*))?"`, 'g'))].map((m) => (m[1] ?? '').split(/\s+/).filter((c) => c !== 'button').join(' ')))].sort();
  assert.deepEqual(kinds(html, 'drawn'), ['', 'drawn-notes', 'play', 'ring-btn', 'song']);
  assert.deepEqual(['privacy.html', 'terms.html', 'confirm.html'].map((f) => kinds(file(f), 'bevel')), [['button-soft'], ['button-soft'], ['button-main', 'button-soft']]);
});

test('John 2026-12-27: the bar wears his drawn wordmark, navy lines with blue letters and a pink shine, never stretched, with no seal on it, and it stays quiet for a screen reader because the link has the name', () => {
  const [, w, h] = header.match(/<img class="bubble-word" src="img\/wordmark\.svg" width="(\d+)" height="(\d+)" alt="">/).map(Number);
  const mark = file('img/wordmark.svg');
  const [, bw, bh] = mark.match(/viewBox="\S+ \S+ (\S+) (\S+)"/).map(Number);
  assert.ok(Math.abs(w / h - bw / bh) < 0.02, `${w}x${h} for a ${bw}x${bh} drawing`);
  assert.equal(declared('.bubble-word', offDesk).width, 'auto');
  assert.doesNotMatch(mark, /<circle|<ellipse|<image|<text/, 'no seal head and no typed letters on the wordmark');
  assert.deepEqual([...mark.matchAll(/(?:stroke|fill)="(#[0-9A-Fa-f]{6})"/g)].map((m) => m[1].toUpperCase()).sort(), ['#141C33', '#6086F2', '#FF9DB8']);
  assert.ok(px(declared('.bubble-word', offDesk).height) <= 48, 'big, but it still fits the 44px bar row on a phone');
});

test('the bar is calm: not sticky, the window gray with a crisp 2px line under it, and taps are 44px', () => {
  const nav = declared('.nav', offDesk);
  assert.notEqual(nav.position, 'fixed');
  assert.notEqual(nav.position, 'sticky');
  assert.equal(flat(nav['border-bottom']), '2px solid #808080', 'a 2px gray line like every window edge');
  assert.equal(nav.background, 'var(--strip)');
  assert.deepEqual(['light', 'dark'].map((mode) => flat(nav.background, palette(mode))), ['#C0C0C0', '#1F2347'], 'John 2026-12-27: in the dark the strip is night blue, so his blue logo stands out');
  assert.ok(ratio(resolve('#6086F2'), resolve(nav.background, palette('dark'))) >= 4, 'the letters of the logo on the night blue');
  assert.equal(declared(':root')['--strip'], 'var(--icy)', 'John 2026-12-22, replicate nostalgiasoup: phones, tablets and short laptops keep the bar, the laptop desk folds it away');
  for (const sel of ['.nav-links a', '.wordmark', '.bevel']) assert.ok(px(declared(sel)['min-height']) >= 44, `${sel} is a 44px tap`);
  assert.equal(declared('.nav-links a')['min-width'], '2.75rem');
});

test('on a phone the links step aside and the wordmark stays, and a tablet shows the links', () => {
  assert.equal(declaredAt('.nav-links', 23.4).display, 'none');
  assert.notEqual(declaredAt('.nav-links', 64).display, 'none');
  assert.equal(declaredAt('.nav-links', 90).display, 'none', 'John 2026-12-22, replicate nostalgiasoup: on the laptop desk the desktop icons take the two links');
});

test('link text meets 4.5 to 1: the two bar links on the gray bar a tablet shows, in light and dark', () => {
  const low = [];
  for (const mode of ['light', 'dark']) {
    const vars = palette(mode);
    const pen = mode === 'light' ? file('img/nav-does.svg').match(/fill="(#[0-9A-F]{6})"/)[1] : '#FFFFFF';
    const got = ratio(resolve(pen, vars), resolve(declared('.nav', offDesk).background, vars));
    if (got < 4.5) low.push(`${mode} ${got.toFixed(2)}`);
  }
  assert.deepEqual(low, []);
  assert.equal(declared(':root[data-mode=dark] .nav-links img').filter, 'brightness(0) invert(1)', 'white handwriting on the night blue');
});

test('links on a page take the link blue at 4.5 to 1 in light and dark, and the bar link under the pointer is underlined', () => {
  assert.equal(declared('a').color, 'var(--link)', 'links take the link blue');
  for (const mode of ['light', 'dark']) assert.ok(ratio(resolve('var(--link)', palette(mode)), resolve('var(--page)', palette(mode))) >= 4.5, mode);
  assert.match(css, /@media \(hover:hover\)\{[^]*\.nav-links a:hover img\{[^}]*border-color:currentColor/);
});

test('a click on a bar link plays the click sound', () => {
  const wears = ['a', 'a[href]', '.nav-links a', '.wordmark'];
  const row = table.find(([ev, sel]) => ev === 'click' && sel.split(',').some((s) => wears.includes(s.trim())));
  assert.equal(row?.[2], 'tap');
});
