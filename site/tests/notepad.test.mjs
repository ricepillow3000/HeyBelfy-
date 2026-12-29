import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css } from './source.mjs';
import { declaredAt, declared, rulesIn } from './css.mjs';
import { resolve, ratio, palette } from './colour.mjs';

const page = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');
const BARS = ['.tile>.window-bar', '.win-founder>.window-bar', '.legal .window-bar'];
const PAGES = ['.tile-body', '.letter', '.legal .window-body', '.gallery .note-pages'];
const onScreen = css.replace(/@media print\{[\s\S]*$/, '');
const pictures = (value = '') => [...value.matchAll(/url\("data:image\/svg\+xml,([^"]*)"\)/g)].map((m) => decodeURIComponent(m[1]));
const px = (v) => parseFloat(v) * (v.endsWith('rem') ? 16 : 1);

test('John 2026-12-27: every title bar is a Win98 Notepad bar, navy on the left fading to the lighter blue, _ and box touching and the x set apart, and even the longest window name ends before the blue gets too light for white words', () => {
  const bar = declared('.window-bar');
  assert.equal(bar.background, 'linear-gradient(90deg,var(--glow),var(--glow-to))');
  assert.equal(declared('.window-name').color, 'var(--name)');
  const names = ['index.html', 'privacy.html', 'terms.html', 'confirm.html'].flatMap((f) => [...page(f).matchAll(/<span class="window-name"[^>]*>([^<]+)</g)].map((m) => m[1].replace(/&#39;/g, "'")));
  assert.ok(names.length >= 20, `${names.length} names looked at`);
  const longest = Math.max(...names.map((n) => `${n} - notepad`.length));
  const words = 2 + px(declared('.window-bar::before').width) + 6 + longest * px(declared('.window-name')['font-size']) * 0.75;
  const buttons = 2 + 3 * px(declared('.window-bar i').width) + 2;
  const reach = words / (words + buttons);
  for (const mode of ['light', 'dark']) {
    const vars = palette(mode);
    const [from, to] = ['var(--glow)', 'var(--glow-to)'].map((v) => resolve(v, vars));
    for (const at of [0, reach]) {
      const got = ratio(resolve('var(--name)', vars), from.map((c, i) => c + (to[i] - c) * at));
      assert.ok(got >= 4.5, `${mode}: a name on the blue at ${Math.round(at * 100)}% is ${got.toFixed(2)}`);
    }
  }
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
});

test('John 2026-12-27: each notepad page is a sunken white page with an empty checkered strip down the right and along the bottom and a streaked corner, all drawn, never tapped, and words never sit under it on a phone or a laptop', () => {
  for (const sel of PAGES) {
    for (const rem of [23.4, 90]) {
      const sheet = declaredAt(sel, rem, onScreen);
      assert.equal(sheet.position, 'relative', `${sel} holds its track`);
      assert.equal(sheet['border-right'], '18px solid transparent', `${sel} keeps a gutter on the right so words and rooms never sit under the track`);
      assert.equal(sheet['border-bottom'], '18px solid transparent', `${sel} and along the bottom`);
      assert.equal(sheet.border, undefined, `${sel} never drops its gutters at ${rem}rem`);
    }
  }
  const gutters = rulesIn(onScreen).flatMap((r) => r.sels.filter((s) => /\.(?:tile-body|letter|window-body|note-pages|welcome-page)$/.test(s)).flatMap((s) => Object.entries(r.decls).filter(([k]) => /^border(?!-radius)/.test(k)).map(([k, v]) => `${s} ${k}:${v}`)));
  assert.deepEqual(gutters, [...PAGES, '.welcome-page'].flatMap((s) => ['right', 'bottom'].map((side) => `${s} border-${side}:18px solid transparent`)).concat('.welcome-page border-width:0 12px 0 0', '.welcome-page border-bottom-width:0'), 'and only the first window on the tiniest phones and on a phone held sideways gives its gutter back, so no other rule, at any width or height, touches a gutter');
  const look = declared(`${PAGES[0]}::after`, onScreen);
  for (const sel of PAGES) assert.deepEqual(declared(`${sel}::after`, onScreen), look, `${sel} shares the one track`);
  assert.equal(look.content, '""');
  assert.equal(look['box-shadow'], 'var(--bevel-in)', 'the sunk edge wraps the page and its track together');
  assert.equal(look.inset, '0 -18px -18px 0', 'over the page and its gutters');
  assert.equal(look['pointer-events'], 'none', 'taps fall through to the room and the letter');
  assert.equal(look.position, 'absolute');
  const [grip] = pictures(declared(':root')['--grip']);
  const [track] = pictures(declared(':root')['--track']);
  assert.match(grip, /shape-rendering='crispEdges'/);
  assert.deepEqual(track.match(/fill='([^']+)'/g), ["fill='#FFFFFF'", `fill='${declared(':root')['--icy']}'`], 'the track is only white and the window gray');
  assert.equal(look.background, 'var(--grip) right 2px bottom 2px/16px 16px no-repeat,var(--track) 0 0/calc(var(--dot,1px)*2) calc(var(--dot,1px)*2)', 'grip in the corner over the little grid, with nothing else behind it');
  assert.equal(look.mask, 'linear-gradient(#000 0 0) 100% 0/18px 100% no-repeat,linear-gradient(#000 0 0) 0 100%/100% 18px no-repeat,linear-gradient(#000 0 0) 0 0/2px 100% no-repeat,linear-gradient(#000 0 0) 0 0/100% 2px no-repeat', 'the grid shows only down the right and along the bottom, with the 2px sunk edge all round, so it never covers the page');
  for (const sel of PAGES) assert.equal(declared(sel).background, 'var(--page)', `${sel} is white like a notepad`);
});

test('John 2026-12-23: every window on every page is either a notepad window with its page, or one of the small pop-ups, and the home page windows follow the pitch, with so far right after the fix since 2026-12-27', () => {
  const notepads = html.match(/<main[\s\S]*<\/main>/)[0].split(/<(?:article|header|div) class="tile /).slice(1);
  const names = notepads.map((t) => t.match(/^[^>]*>\s*<div class="window-bar"[^>]*><span class="window-name">([^<]+)<\/span>[\s\S]*?<div class="tile-body/)?.[1]);
  assert.deepEqual(names, ['the problem', 'the fix', 'so far', 'mornings', 'desk', 'front door', 'shelf', 'who it&#39;s for', 'stickers', 'why a seal', 'the ask'], 'each one has a name on its bar and its page under it');
  assert.match(html.match(/<dialog class="window win-founder[\s\S]*<\/main>/)[0], /<div class="letter">/, 'the notes have their letter page');
  const windows = [...html.matchAll(/<(?:div|dialog) class="window( [^"]*)?"/g)].map((m) => (m[1] ?? '').trim().split(' ')[0]);
  assert.deepEqual(windows.sort(), ['photo', 'photo', 'photo', 'photo', 'photo', 'photo', 'win-founder'].sort());
  for (const f of ['privacy.html', 'terms.html', 'confirm.html']) assert.match(page(f), /<main id="top" class="legal">\s*<div class="window">\s*<div class="window-bar">[\s\S]*?<div class="window-body">/, `${f} is one notepad window`);
  assert.doesNotMatch(css, /\.photo[^{}]*::after\{[^}]*data:image/, 'the pop-ups stay plain');
});
