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

test('John 2026-12-23: every title bar is a Win98 Notepad bar, navy on the left fading through deep indigo to the edge blue, white words on both ends, _ and box touching and the x set apart', () => {
  const bar = declared('.window-bar');
  assert.equal(bar.background, 'linear-gradient(90deg,var(--ink),var(--deep),var(--edge))');
  for (const end of ['var(--ink)', 'var(--deep)', 'var(--edge)']) assert.ok(ratio(resolve('var(--white)'), resolve(end)) >= 4.5, `white on ${end}`);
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

test('the notepad windows (four rooms, the notes, the privacy and terms pages) get an info strip with honest menu words, and the Explorer box and photo pop-ups do not, like the reference', () => {
  const strip = declared(`${BARS[0]}::after`);
  for (const sel of BARS) assert.deepEqual(declared(`${sel}::after`), strip, `${sel} shares the one strip`);
  const words = strip.content?.match(/^"([^"]+)" \/ ""$/)?.[1];
  assert.ok(words, 'the words are decoration: their alt text is empty so screen readers skip them');
  assert.match(words, /^[a-z ]+$/, 'menu words only: no counts, no numbers, no made up likes');
  assert.match(words, /file/);
  assert.equal(strip.position, 'absolute');
  assert.equal(strip.top, '100%', 'right under the title bar');
  assert.ok(px(strip['font-size']) >= 14, '14px at least');
  assert.equal(strip['pointer-events'], 'none');
  assert.equal(declaredAt(BARS[0], 90)['margin-bottom'], strip.height, 'on a laptop the bar leaves exactly the strip height free under it');
  assert.deepEqual([declaredAt(BARS[0], 23.4)['margin-bottom'], declaredAt(`${BARS[0]}::after`, 23.4).display, declaredAt(PAGES[0], 23.4).border, declaredAt(`${PAGES[0]}::after`, 23.4).display], ['0', 'none', '0', 'none'], 'a phone skips the menu row and the scroll track, so the page stays short');
  assert.equal(declared('.window-bar::after').content, undefined, 'no strip on the photos');
  assert.equal(declared(`${BARS[0]} .window-name::after`).content, '" - notepad" / ""', 'the title reads "bedroom - notepad" and the name for screen readers stays "bedroom"');
});

test('each notepad page is a sunken white page with a dotted scroll track down the right, a dotted band along the bottom and a resize grip in the corner, all drawn, never tapped', () => {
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
  const [thumb, grip] = pictures(look.background);
  const [dots] = pictures(look['--dots']);
  assert.ok(grip && dots, 'a drawn grip and one drawn dot pattern');
  assert.match(thumb, /fill='%23FF9DB8'|fill='#FF9DB8'/, 'John 2026-12-23: a pink scroll thumb at the top of the track');
  assert.match(look.background, /^url\("[^"]*"\) right 2px top 2px\/16px 32px no-repeat,url\("[^"]*"\) right 2px bottom 2px\/16px 16px no-repeat,var\(--dots\) right 2px top 2px\/16px calc\(100% - 4px\) no-repeat,var\(--dots\) left 2px bottom 2px\/calc\(100% - 4px\) 16px no-repeat$/, 'grip in the corner, the dots down the right and along the bottom, inside the 2px sunk edge, nothing tiled');
  for (const a of [thumb, grip, dots]) assert.match(a, /shape-rendering='crispEdges'/);
  assert.match(dots, /<pattern id='d' width='2' height='2'/, 'a one pixel checker like the Win98 scroll track');
  assert.equal(declared('.letter').background, 'var(--white)');
  assert.equal(declared('.tile-body').background, 'var(--white)', 'the room pages are white like a notepad');
});

test('every window on every page is either a notepad window with its page, or one of the small pop-ups', () => {
  const notepads = [...html.matchAll(/<article class="tile [\s\S]*?<\/article>/g)].map((m) => m[0]);
  assert.equal(notepads.length, 4);
  for (const t of notepads) assert.match(t, /<div class="window-bar" id="[a-z]+">[\s\S]*?<div class="tile-body/, 'a room has its page under its bar');
  assert.match(html.match(/<div class="window win-founder[\s\S]*<\/main>/)[0], /<div class="letter">/, 'the notes have their letter page');
  const windows = [...html.matchAll(/<(?:div|dialog) class="window( [^"]*)?"/g)].map((m) => (m[1] ?? '').trim().split(' ')[0]);
  assert.deepEqual(windows.sort(), ['photo', 'photo', 'photo', 'photo', 'photo', 'win-founder'].sort());
  for (const f of ['privacy.html', 'terms.html']) assert.match(page(f), /<main id="top" class="legal">\s*<div class="window">\s*<div class="window-bar">[\s\S]*?<div class="window-body">/, `${f} is one notepad window`);
  assert.doesNotMatch(css, /\.photo[^{}]*::after\{[^}]*data:image/, 'the pop-ups stay plain');
});
