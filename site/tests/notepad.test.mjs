import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css } from './source.mjs';
import { declaredAt, declared } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const page = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');
const BARS = ['.tile>.window-bar', '.win-founder>.window-bar', '.legal .window-bar'];
const PAGES = ['.tile-body', '.letter', '.legal .window-body'];
const pictures = (value = '') => [...value.matchAll(/url\("data:image\/svg\+xml,([^"]*)"\)/g)].map((m) => decodeURIComponent(m[1]));
const px = (v) => parseFloat(v) * (v.endsWith('rem') ? 16 : 1);

test('John 2026-12-23: every title bar is a Win98 Notepad bar in the cozy blues, deep on the left fading to the edge blue, white words on both ends, _ and box touching and the x set apart', () => {
  const bar = declared('.window-bar');
  assert.equal(bar.background, 'linear-gradient(90deg,var(--glow),var(--glow-to))');
  for (const end of ['var(--glow)', 'var(--glow-to)']) assert.ok(ratio(resolve('var(--name)'), resolve(end)) >= 4.5, `white on ${end}`);
  assert.equal(bar.gap, '0', 'the _ and box buttons touch');
  assert.equal(declared('.window-bar i:nth-of-type(3)')['margin-left'], '2px', 'the x stands 2px apart');
});

test('every title bar starts with a tiny hand made pixel notepad icon that adds nothing to the accessibility tree', () => {
  const icon = declared('.window-bar::before');
  assert.equal(icon.content, '""', 'an empty box: screen readers skip it');
  assert.equal(px(icon.width), 16);
  assert.equal(px(icon.height), 16);
  const [art] = pictures(icon.background);
  assert.ok(art, 'the icon is a drawn picture');
  assert.match(art, /viewBox='0 0 16 16'/, 'drawn on a 16 by 16 pixel grid');
  assert.match(art, /shape-rendering='crispEdges'/, 'crisp pixels, no blur');
  assert.doesNotMatch(art, /<(image|use|text|linearGradient|radialGradient)/, 'only hand placed shapes');
});

test('John 2026-12-23: the pretend file and edit menu is gone, so the first line under a title bar is about Belfy, and the title still ends in notepad for the eyes only', () => {
  for (const sel of BARS) {
    assert.equal(declared(`${sel}::after`).content, undefined, `${sel} has no menu row that does nothing`);
    assert.equal(declared(`${sel} .window-name::after`).content, '" - notepad" / ""', 'the title reads "the fix - notepad" and the name for screen readers stays "the fix"');
  }
  assert.equal(declared('.window-bar::after').content, undefined);
  assert.deepEqual([declaredAt(PAGES[0], 23.4).border, declaredAt(`${PAGES[0]}::after`, 23.4).display], ['0', 'none'], 'a phone skips the scroll track, so the page stays short');
});

test('John 2026-12-23: each notepad page is a sunken white page with a plain, empty scroll track down the right and along the bottom and a resize grip in the corner, all drawn, never tapped', () => {
  for (const sel of PAGES) {
    const sheet = declared(sel);
    assert.equal(sheet.position, 'relative', `${sel} holds its track`);
    assert.equal(sheet['border-right'], '18px solid transparent', `${sel} keeps a gutter on the right so words and rooms never sit under the track`);
    assert.equal(sheet['border-bottom'], '18px solid transparent', `${sel} and along the bottom`);
  }
  const look = declared(`${PAGES[0]}::after`);
  for (const sel of PAGES) assert.deepEqual(declared(`${sel}::after`), look, `${sel} shares the one track`);
  assert.equal(look.content, '""');
  assert.equal(look['box-shadow'], 'var(--bevel-in)', 'the sunk edge wraps the page and its track together');
  assert.equal(look.inset, '0 -18px -18px 0', 'over the page and its gutters');
  assert.equal(look['pointer-events'], 'none', 'taps fall through to the room and the letter');
  assert.equal(look.position, 'absolute');
  const [grip] = pictures(declared(':root')['--grip']);
  const [track] = pictures(declared(':root')['--track']);
  assert.match(grip, /shape-rendering='crispEdges'/);
  assert.deepEqual(track.match(/fill='([^']+)'/g), [`fill='${declared(':root')['--icy']}'`], 'the track is one flat icy colour');
  assert.match(look.background, /^var\(--grip\) right 2px bottom 2px\/16px 16px no-repeat,var\(--track\) right 2px top 2px\/16px calc\(100% - 4px\) no-repeat,var\(--track\) left 2px bottom 2px\/calc\(100% - 4px\) 16px no-repeat$/, 'grip in the corner, the track down the right and along the bottom, inside the 2px sunk edge, nothing tiled');
  assert.equal(declared('.letter').background, 'var(--page)');
  assert.equal(declared('.tile-body').background, 'var(--page)', 'the pages are white like a notepad');
});

test('John 2026-12-23: every window on every page is either a notepad window with its page, or one of the small pop-ups, and the home page windows follow the pitch', () => {
  const notepads = html.match(/<main[\s\S]*<\/main>/)[0].split(/<(?:article|header|div) class="tile /).slice(1);
  const names = notepads.map((t) => t.match(/^[^>]*>\s*<div class="window-bar"[^>]*><span class="window-name">([^<]+)<\/span>[\s\S]*?<div class="tile-body/)?.[1]);
  assert.deepEqual(names, ['the problem', 'the fix', 'mornings', 'desk', 'front door', 'shelf', 'who it&#39;s for', 'so far', 'stickers', 'why a seal', 'the ask'], 'each one has a name on its bar and its page under it');
  assert.match(html.match(/<div class="window win-founder[\s\S]*<\/main>/)[0], /<div class="letter">/, 'the notes have their letter page');
  const windows = [...html.matchAll(/<(?:div|dialog) class="window( [^"]*)?"/g)].map((m) => (m[1] ?? '').trim().split(' ')[0]);
  assert.deepEqual(windows.sort(), ['photo', 'photo', 'photo', 'photo', 'photo', 'win-founder'].sort());
  for (const f of ['privacy.html', 'terms.html']) assert.match(page(f), /<main id="top" class="legal">\s*<div class="window">\s*<div class="window-bar">[\s\S]*?<div class="window-body">/, `${f} is one notepad window`);
  assert.doesNotMatch(css, /\.photo[^{}]*::after\{[^}]*data:image/, 'the pop-ups stay plain');
});
