import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';
import { flat, resolve, ratio, lum } from './colour.mjs';

const colourOf = (decls) => {
  const long = decls['outline-color'];
  const short = (decls.outline ?? '').match(/(var\(--[\w-]+\)|#[0-9A-Fa-f]{6})/)?.[1];
  return long ?? short;
};
const FACES = { sea: 'var(--sea)', icy: 'var(--icy)', white: 'var(--white)', pink: 'var(--pink)', deep: 'var(--deep)', peri: 'var(--peri)' };

test('the plain focus ring holds 3 to 1 on every face a link or button can sit on outside the dark footer', () => {
  const ring = colourOf(declared(':focus-visible'));
  assert.ok(ring, 'a base ring');
  for (const face of ['sea', 'icy', 'white', 'pink', 'peri']) assert.ok(ratio(resolve(ring), resolve(FACES[face])) >= 3, `${ring} on ${face}`);
});

test('the bevel ring is drawn inside an icy face, so it must be dark: never the white of the footer ring', () => {
  const ring = colourOf(declared('.bevel:focus-visible'));
  assert.ok(ratio(resolve(ring), resolve(FACES.icy)) >= 3, `${ring} on the icy bevel face`);
});

test('a white ring appears only where the face behind it is dark: footer links and the licences drawer, the close button on a blue title bar, the seal photos on the desk, the time machine on the dark carpet, the hero links, email box and join on a phone or tablet, the join on the dimmed ask photo, and John 2026-12-23: the name on the desk and the little Belfy in the room photos, who also gets a dark band so she shows on a light wall', () => {
  const white = rulesIn().filter((r) => /:focus-visible/.test(r.sels.join()) && colourOf(r.decls) && lum(resolve(colourOf(r.decls))) > 0.8);
  assert.ok(white.length >= 1);
  for (const r of white) for (const sel of r.sels) assert.match(sel, /^(\.wordmark:focus-visible$|\.foot a:focus-visible$|\.foot summary:focus-visible$|\.photo \.window-bar \.bevel:focus-visible$|\.win-logo:focus-visible$|\.stick:focus-visible$|\.time-machine:focus-visible$|\.see-alarm:focus-visible$|\.hero (\.privacy a|input|\.drawn):focus-visible$|\.tile-ask \.drawn:focus-visible$|\.belfy-px:focus-visible$)/, `${sel} would put a white ring on a light face`);
  assert.equal(declared('.belfy-px:focus-visible')['box-shadow'], '0 0 0 2px var(--ink)');
  for (const end of ['--glow', '--glow-to']) assert.ok(ratio(resolve(colourOf(declared('.photo .window-bar .bevel:focus-visible'))), resolve(`var(${end})`)) >= 3, `the close ring on ${end}`);
  assert.equal(flat(declared('.taskbar').background), '#FFFFFF');
  for (const sel of ['.start', '.quick']) assert.equal(flat(declared(`${sel}:focus-visible`).outline), '1px dotted #000000', `${sel} sits on the white bar, so its ring is black`);
});

test('every dark footer link has a ring that holds 3 to 1 on the deep navy footer and the desk, the licences drawer has the same light ring, and the start menu keeps the dark ring', () => {
  const foot = rulesIn().find((r) => r.sels.includes('.foot a:focus-visible'));
  assert.ok(foot, 'footer links get their own ring');
  assert.ok(foot.sels.includes('.foot summary:focus-visible'), 'his licences drawing sits right on the navy too');
  assert.ok(ratio(resolve(colourOf(foot.decls)), resolve(FACES.deep)) >= 3);
  for (const [sel, rems] of [['.stick', 90], ['.see-alarm', 23.4], ['.hero .privacy a', 48]]) assert.ok(ratio(resolve(colourOf(declaredAt(`${sel}:focus-visible`, rems))), resolve('var(--desk)')) >= 3, `${sel} needs a light ring on the desk`);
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

test('John 2026-12-23: the matterhorn is one of the nine stamps in the stickers window, cut to the same shape as the seal stamps, so it never covers Belfy or a button', () => {
  assert.equal([...html.match(/<div class="sheet">[\s\S]*?<\/div>/)[0].matchAll(/<button class="(?:gif|mountain)"/g)].length, 9);
  for (const rem of REMS) {
    const [stamp, seal] = [declaredAt('.mountain', rem), declaredAt('.gif', rem)];
    assert.equal(stamp.position, 'relative', `in the sheet at ${rem}rem`);
    for (const prop of ['aspect-ratio', 'padding', 'border', 'display']) assert.equal(stamp[prop], seal[prop], `${prop} at ${rem}rem`);
  }
});

test('John 2026-12-23: phones set the time machine beside Belfy, in the flow, so it can never cover a button', () => {
  assert.equal(declaredAt('.capsule', 23.4).display, 'contents', 'the time machine joins her row');
  const machine = declaredAt('.time-machine', 23.4);
  assert.deepEqual([machine.display, machine.position], ['grid', 'relative']);
  assert.ok(parseFloat(machine['min-width']) * 16 >= 44 && parseFloat(machine['min-height']) * 16 >= 44, 'and is at least 44px to tap');
  assert.equal(declaredAt('.hero', 23.4)['padding-top'], 'var(--s2)', 'a phone has a short band above the headline');
  assert.equal(declaredAt('.hero', 60)['padding-top'], 'var(--s4)', 'tablets need no band at the top, the time machine stands beside the globe');
});

test('the time machine never starts over the nav', () => {
  for (const rem of REMS) assert.doesNotMatch(declaredAt('.time-machine', rem).top ?? '', /^-/, `it starts inside the hero at ${rem}rem`);
  assert.match(html, /<header class="nav"/);
});
