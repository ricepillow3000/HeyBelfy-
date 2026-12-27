import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, outsideMedia, offDesk, blocks } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';
import { resolve, ratio, palette } from './colour.mjs';

const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
const px = (v) => (v?.endsWith('rem') ? parseFloat(v) * 16 : v?.endsWith('px') ? parseFloat(v) : NaN);

test('the page never scrolls sideways: the main column clips what pokes out', () => {
  assert.equal(declared('main')['overflow-x'], 'clip', 'a scrollbar makes 100vw wider than the page, clip the overflow');
});

test('John 2026-12-27: his colours keep words at 4.5 to 1 on every face that holds words, the gray window frame too, and the two mid blues that cannot do that hold only pictures', () => {
  for (const [zone, ink] of [['--icy', '--ink'], ['--icy', '--deep'], ['--white', '--ink'], ['--white', '--edge'], ['--white', '--link'], ['--pink', '--ink'], ['--desk', '--ink'], ['--edge', '--white'], ['--deep', '--white'], ['--indigo', '--white'], ['--glow', '--white']]) {
    assert.ok(ratio(resolve(`var(${ink})`), resolve(`var(${zone})`)) >= 4.5, `${ink} on ${zone}`);
  }
  const gray = [['.tile>h3', '.tile'], ['.note-tab', '.note-tab'], ['.founder', '[role="tabpanel"]'], ['.founder span', '[role="tabpanel"]'], ['.founder strong', '[role="tabpanel"]'], ['.caption', '[role="tabpanel"]'], ['.song-note', '[role="tabpanel"]'], ['.gallery-foot', '.gallery-foot'], ['.bevel', '.bevel'], ['.start-menu', '.start-menu'], ['.window-bar i', '.window-bar i']];
  for (const mode of ['light', 'dark']) for (const [sel, face] of gray) {
    const vars = palette(mode);
    assert.equal(declared(face).background, 'var(--icy)', `${face} is the gray`);
    const got = ratio(resolve((declared(sel).color ?? 'var(--words)').replace(/^#(\w)(\w)(\w)$/, '#$1$1$2$2$3$3'), vars), resolve('var(--icy)', vars));
    assert.ok(got >= 4.5, `${mode}: ${sel} on the gray is ${got.toFixed(2)}`);
  }
  assert.equal(declared('.start-menu a').color, 'inherit', 'every menu row takes the black of the menu');
  for (const sel of ['.start-menu a:hover', '.start-menu a:focus-visible']) assert.deepEqual([declared(sel).color, declared(sel).background], ['#fff', '#000080'], `${sel} is white on navy, 16 to 1`);
  for (const pictures of ['.sheet', '.toys']) assert.match(declared(pictures).background, /^var\(--(sea|peri)\)$/);
  const stickers = html.match(/<div class="tile-body">\s*<div class="sheet">[\s\S]*?<\/article>/)[0];
  assert.equal(stickers.replace(/<[^>]+>/g, '').trim(), '', 'no loose words on the blue sticker sheet');
  assert.ok(ratio(resolve(declared('.caption').color), resolve('var(--icy)')) >= 4.5, 'captions read on the ice');
  assert.ok(ratio(resolve(declared('.caption').color), resolve('var(--white)')) >= 4.5, 'and on white');
});

test('John 2026-12-27: start is a flat button big enough for a thumb on a phone and never under 24px for a mouse, the menu opens from start, and every line in the menu is a flat Win98 row, 44px for a thumb and 36px on the laptop desk', () => {
  const bar = html.match(/<nav class="taskbar"[\s\S]*?<\/nav>/)[0];
  assert.match(bar, /<button class="start" type="button" aria-expanded="false" aria-controls="start-menu">/);
  assert.match(bar, /<div class="start-menu" id="start-menu"[^>]* hidden>/);
  for (const sel of ['.start', '.quick']) {
    const [phone, laptop] = [declared(sel, outsideMedia), declared(sel)];
    for (const side of ['min-width', 'min-height']) {
      assert.ok(px(phone[side]) >= 44, `${sel} ${side} on a phone`);
      assert.ok(px(laptop[side]) >= 24, `${sel} ${side} on a laptop`);
    }
  }
  const lines = [...bar.matchAll(/<li(?: class="etched")?><a(?: class="([^"]*)")? href="#/g)].map((m) => m[1] ?? 'plain');
  assert.deepEqual(lines, ['plain', 'task', 'task', 'task', 'plain', 'task', 'task', 'task']);
  assert.deepEqual([px(declared('.start-menu a', offDesk)['min-height']), px(declared('.start-menu a', desk)['min-height'])], [44, 36]);
});

test('no lonely last words: the headline and lede balance, the letter lines pretty-wrap', () => {
  assert.equal(declared('h1')['text-wrap'], 'balance');
  assert.equal(declared('h2')['text-wrap'], 'balance');
  assert.equal(declared('p')['text-wrap'], 'pretty');
});

test('an empty status line under a form takes no room', () => {
  const note = declared('.form-note:empty');
  assert.equal(note['min-height'], '0');
  assert.equal(note.margin, '0');
});

test('no word on the page is smaller than 14px, except the 13px names on the title bars, the tiny glyphs inside the window buttons, the 12px clock John drew small in the corner, and (John 2026-12-27, "exactly how Nostalgia is") on the laptop desk only the 12px icon names and the 11px start menu', () => {
  const allowed = { '.window-name': 13, '.window-bar i': 12, '.photo .window-bar .bevel': 12, '.tray-clock': 12 };
  const deskOnly = { '.start-menu a': 11 };
  for (const sel of ['.desk-icon span', '.desk-icons .toy span']) allowed[sel] = 12;
  assert.equal(declared('.desk-icons', offDesk).display, 'none', 'the small icon names are never on a phone or a tablet');
  const small = [];
  let looked = 0;
  for (const [r, sizes] of [...rulesIn(offDesk).map((x) => [x, allowed]), ...rulesIn(desk).map((x) => [x, { ...allowed, ...deskOnly }])]) {
    const size = px(r.decls['font-size'] ?? r.decls.font?.match(/[\d.]+(?:rem|px)/)?.[0] ?? '');
    if (Number.isNaN(size)) continue;
    looked++;
    for (const sel of r.sels) if (size < (sizes[sel] ?? 14)) small.push(`${sel} is ${size}px`);
  }
  assert.deepEqual(small, []);
  assert.ok(looked >= 15, `${looked} sizes looked at`);
  for (const sel of ['.window-name', '.caption', '.capsule-line']) {
    for (const rem of [23.4, 48, 90]) assert.ok(px(declaredAt(sel, rem)['font-size']) >= 13, `${sel} is 13px at the least at ${rem}rem`);
  }
  assert.match(css, /\.window-bar i\{[^}]*font-size:\.75rem/);
});

test('words that are drawn as pictures keep a size you can read, at every width and height: the day labels, the alarm clock, the see the alarm words and the dark mode words', () => {
  const sizes = (end) => rulesIn(css).flatMap((r) => r.sels.filter((s) => end.test(s)).flatMap((s) => Object.entries(r.decls).filter(([k]) => /^(?:(?:min-|max-)?(?:width|height|inline-size|block-size)|aspect-ratio|scale|zoom|transform|padding.*|grid-template.*)$/.test(k)).map(([k, v]) => `${s} ${k}:${v}`)));
  assert.deepEqual(sizes(/\.label$/), ['.label width:auto', '.label height:2.75rem'], 'good day and bad day are 44px tall');
  assert.deepEqual(sizes(/\.clock(?:-row| img)?$/), ['.clock-row grid-template-columns:78fr 454fr 51fr', '.clock-row width:min(19rem,100%)', '.clock img width:100%', '.clock img height:auto'], 'the clock fills its 19rem row');
  const ink = sizes(/\.ink$/);
  assert.ok(ink.length >= 2, 'the see the alarm words were read');
  for (const size of ink) assert.ok(size === '.see-alarm .ink aspect-ratio:368/78' || (/^\.see-alarm \.ink width:/.test(size) && px(size.split(':')[1]) >= 120), size);
  assert.deepEqual(sizes(/\.to-(?:dark|light)$|\.mode-switch (?:img|>\s*img)$/), [], 'the dark mode words show at their own size');
  const drawn = [...html.matchAll(/<img class="to-(\w+)" src="[^"]+" width="(\d+)" height="(\d+)"/g)].map((m) => m.slice(1));
  assert.deepEqual(drawn, [['dark', '62', '17'], ['light', '67', '23']]);
});
