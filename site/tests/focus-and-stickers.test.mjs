import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const colourOf = (decls) => {
  const long = decls['outline-color'];
  const short = (decls.outline ?? '').match(/(var\(--[\w-]+\)|#[0-9A-Fa-f]{6})/)?.[1];
  return long ?? short;
};
const FACES = { sea: 'var(--sea)', icy: 'var(--icy)', white: 'var(--white)', pink: 'var(--pink)', indigo: 'var(--indigo)', peri: 'var(--peri)' };

test('the plain focus ring holds 3 to 1 on every face a link or button can sit on outside the dark footer', () => {
  const ring = colourOf(declared(':focus-visible'));
  assert.ok(ring, 'a base ring');
  for (const face of ['sea', 'icy', 'white', 'pink', 'peri']) assert.ok(ratio(resolve(ring), resolve(FACES[face])) >= 3, `${ring} on ${face}`);
});

test('the bevel ring is drawn inside an icy face, so it must be dark: never the white of the footer ring', () => {
  const ring = colourOf(declared('.bevel:focus-visible'));
  assert.ok(ratio(resolve(ring), resolve(FACES.icy)) >= 3, `${ring} on the icy bevel face`);
});

test('a white ring appears only where the face behind it is dark: footer links, the taskbar pills, the bubble on the sea and the J on its indigo plate', () => {
  const white = rulesIn().filter((r) => /:focus-visible/.test(r.sels.join()) && ['var(--white)', '#FFFFFF'].includes(colourOf(r.decls)));
  assert.ok(white.length >= 1);
  for (const r of white) for (const sel of r.sels) assert.match(sel, /^(\.foot a:focus-visible|\.taskbar \.glossy:focus-visible|\.win-logo:focus-visible$)/, `${sel} would put a white ring on a light face`);
});

test('every dark footer link has a ring that holds 3 to 1 on indigo, and the start menu and the licences bevels keep the dark ring', () => {
  const foot = rulesIn().find((r) => r.sels.includes('.foot a:focus-visible'));
  assert.ok(foot, 'footer links get their own ring');
  assert.ok(ratio(resolve(colourOf(foot.decls)), resolve(FACES.indigo)) >= 3);
  assert.doesNotMatch(css, /\.foot :focus-visible|\.start-menu :focus-visible/, 'no blanket white ring that reaches the bevels inside');
  assert.ok(ratio(resolve(colourOf(declared('.bevel:focus-visible'))), resolve(FACES.icy)) >= 4.5);
});

test('the bubble ring is an ink 3px line outside a white band and the round indigo ring, 3 to 1 on the sea blue', () => {
  const ring = declared('.win-logo:focus-visible');
  assert.equal(ring.outline, '3px solid var(--ink)');
  assert.equal(ring['outline-offset'], '.75rem', 'the ring clears the 8px indigo ring: .75rem is 12px, and a px unit would not');
  assert.ok(ratio(resolve('var(--ink)'), resolve(FACES.sea)) >= 3);
});

const REMS = [20, 23.4, 30, 48, 64, 80, 90, 120];

test('the matterhorn and its word sticker are placed from the same two numbers at every width, the sticker beside or under the mountain, never on it', () => {
  for (const rem of REMS) {
    const hill = declaredAt('.mountain', rem);
    const note = declaredAt('.word-note', rem);
    assert.equal(hill.left, 'var(--mx)', `mountain left at ${rem}rem`);
    assert.equal(hill.top, 'var(--my)', `mountain top at ${rem}rem`);
    const holder = declaredAt('.capsule', rem);
    assert.match(holder['--mx'] ?? '', /\S/, `a place for it at ${rem}rem`);
    assert.match(holder['--my'] ?? '', /\S/);
    if (rem >= 80) {
      assert.deepEqual([note.left, note.top, note.bottom], ['var(--mx)', 'auto', 'calc(100% - var(--my) + .25rem)'], 'on a laptop the sticker stands right above the mountain, lined up with its left edge');
      continue;
    }
    const across = note.left === 'var(--mx)' ? 0 : parseFloat(note.left.match(/^calc\(var\(--mx\) \+ ([\d.]+)rem\)$/)?.[1] ?? NaN);
    const down = note.top === 'var(--my)' ? 0 : parseFloat(note.top.match(/^calc\(var\(--my\) \+ ([\d.]+)rem\)$/)?.[1] ?? NaN);
    assert.ok(!Number.isNaN(across) && !Number.isNaN(down), `the sticker is placed from --mx and --my at ${rem}rem: ${note.left} ${note.top}`);
    const wide = rem < 48 ? 6.1 : 6;
    assert.ok(across >= wide + 0.1 || down >= 6.5, `the sticker clears the mountain button (${wide}rem wide, 6.5rem tall) at ${rem}rem`);
  }
});

test('the sticker is narrow enough to sit beside the headline column on a laptop and wraps inside the band on a phone', () => {
  assert.ok(parseFloat(declared('.word-note').width) <= 11);
  assert.ok(parseFloat(declaredAt('.word-note', 90).width) * 16 <= 150, 'it fits outside the tile on a 1280px screen');
  assert.equal(declaredAt('.capsule', 23.4).display, 'contents', 'phones set the matterhorn beside Belfy and its sticker under her');
  assert.equal(declaredAt('.nokia-note', 23.4).display, 'none', 'phones drop the note beside the time capsule, so nothing lands on the headline');
  const nokia = declaredAt('.nokia', 23.4);
  assert.deepEqual([nokia.display, nokia.position], ['grid', 'static'], 'the time capsule is in the row under the form on a phone: it can never cover a button');
  assert.ok(parseFloat(nokia['min-width']) * 16 >= 44 && parseFloat(nokia['min-height']) * 16 >= 44, 'and is at least 44px to tap');
  assert.equal(declaredAt('.hero', 23.4)['padding-top'], '2.5rem', 'a phone has a short band above the headline');
  assert.equal(declaredAt('.hero', 60)['padding-top'], 'var(--s4)', 'tablets need no band at the top, the toys stand beside the globe');
});

test('every desk piece is placed in the margins or in the band at the end of the hero, never over the nav', () => {
  for (const sel of ['.mountain', '.nokia']) {
    for (const rem of REMS) {
      const top = declaredAt(sel, rem).top;
      if (top) assert.doesNotMatch(top, /^-/, `${sel} starts inside the hero at ${rem}rem`);
    }
  }
  assert.match(html, /<header class="nav"/);
});

test('on a phone the planted sticker drops into its own row under Belfy, centred, so it never lands on the headline or a pill', () => {
  const note = declaredAt('.word-note', 23.4);
  assert.equal(note.position, 'static');
  assert.equal(note['grid-area'], '4 / 1 / 5 / 4');
  assert.equal(note.width, '10.5rem');
  assert.ok(10.5 * 16 <= 360 - 2 * 20, 'it fits inside the hero padding on the narrowest phone');
});
