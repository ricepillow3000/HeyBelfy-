import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { boot, node } from './boot.mjs';
import { css, html, js } from './source.mjs';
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
  for (const r of white) for (const sel of r.sels) assert.match(sel, /^(\.wordmark:focus-visible$|\.foot a:focus-visible$|\.foot summary:focus-visible$|\.photo \.window-bar \.bevel:focus-visible$|\.win-logo:focus-visible$|\.stick:focus-visible$|\.time-machine:focus-visible$|\.see-alarm:focus-visible$|\.hero (\.privacy a|input|\.drawn):focus-visible$|\.tile-ask \.drawn:focus-visible$|\.belfy-px:focus-visible$|\.phone:focus-visible$)/, `${sel} would put a white ring on a light face`);
  for (const sel of ['.belfy-px', '.phone']) assert.equal(declared(`${sel}:focus-visible`)['box-shadow'], '0 0 0 2px var(--ink)', `${sel} gets a dark band under the white ring`);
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

test('John 2026-12-27: nine seal and clock stickers fill the stickers window, all one shape with no frame round them, so none covers Belfy or a button', () => {
  const sheet = html.match(/<div class="sheet">[\s\S]*?<\/div>/)[0];
  assert.equal([...sheet.matchAll(/<button class="gif"/g)].length, 9);
  assert.equal([...sheet.matchAll(/<button\b/g)].length, 9, 'and nothing else is in there');
  for (const rem of REMS) {
    const d = declaredAt('.gif', rem);
    assert.ok(!['absolute', 'fixed'].includes(d.position), `in the sheet at ${rem}rem`);
    assert.deepEqual([d['aspect-ratio'], d.padding, d.border, d.background, d.display], ['4/3', '0', '0', 'none', 'grid'], `at ${rem}rem`);
  }
});

test('John 2026-12-27: the matterhorn is gone everywhere: no button, no peaks, no flag, no snow, no code', () => {
  assert.doesNotMatch(html, /matterhorn|class="(?:mountain|puff|flag|note-peak|peak)\b|#peak/);
  assert.doesNotMatch(css, /\.(?:mountain|puff|flag|note-peak|peak|planted|dropped)\b|@keyframes (?:puff|wave-flag)/);
  assert.doesNotMatch(js, /mountain|matterhorn|planted/);
});

test('the four toys under the stickers are flat, crisp pixel art with no gradients', () => {
  for (const name of ['toy-pc', 'toy-mine', 'toy-floppy', 'toy-bin']) {
    const art = readFileSync(new URL(`../img/${name}.svg`, import.meta.url), 'utf8');
    assert.match(art, /shape-rendering="crispEdges"/, name);
    assert.doesNotMatch(art, /gradient|filter|<circle/i, name);
  }
});

const loose = () => {
  const style = {};
  const piece = node({
    moved: false,
    style: { getPropertyValue: (k) => style[k] ?? '', setProperty: (k, v) => { style[k] = v; }, removeProperty: (k) => { delete style[k]; } },
    getBoundingClientRect: () => {
      const [dx, dy] = [parseFloat(style['--dx']) || 0, parseFloat(style['--dy']) || 0];
      return { left: 100 + dx, right: 180 + dx, top: 200 + dy, bottom: 290 + dy, width: 80, height: 90 };
    },
    closest: (sel) => (sel === '.hero, .tile-body' ? { getBoundingClientRect: () => ({ left: 0, right: 1440, top: 0, bottom: 800 }) } : null),
    removeEventListener(type, fn) { this.heard[type] = (this.heard[type] ?? []).filter((f) => f !== fn); },
  });
  boot({ lists: { [js.match(/const PIECES = '([^']+)'/)[1]]: [piece] } });
  return { piece, style };
};

test('arrow keys move a loose piece one step at a time, and never off the top of its window or off the screen', () => {
  const { piece, style } = loose();
  const key = (k) => { let stopped = false; piece.fire('keydown', { key: k, preventDefault() { stopped = true; } }); return stopped; };
  assert.equal(key('ArrowRight'), true);
  assert.equal(style['--dx'], '16px');
  key('ArrowDown');
  assert.equal(style['--dy'], '16px');
  key('ArrowLeft');
  key('ArrowLeft');
  assert.equal(style['--dx'], '-16px');
  assert.equal(key('Tab'), false, 'other keys are left alone');
  for (let i = 0; i < 40; i++) key('ArrowUp');
  assert.equal(style['--dy'], '-200px', 'stops at the top of its window');
  for (let i = 0; i < 200; i++) key('ArrowRight');
  assert.equal(style['--dx'], '1260px', 'stops at the screen edge');
});

test('a finger drags a loose piece too, and only a finger or mouse that really moved counts as a drag', () => {
  const { piece, style } = loose();
  const down = { pointerType: 'touch', button: 0, pointerId: 1, clientX: 140, clientY: 240 };
  piece.fire('pointerdown', down);
  assert.equal(piece.classList.contains('lifted'), true);
  piece.fire('pointermove', { ...down, clientX: 142 });
  assert.equal(piece.moved, false, 'a shaky tap is still a tap');
  piece.fire('pointermove', { ...down, clientX: 190, clientY: 300 });
  assert.deepEqual([style['--dx'], style['--dy']], ['50px', '60px']);
  assert.equal(piece.moved, true);
  piece.fire('pointerup', down);
  assert.equal(piece.classList.contains('lifted'), false);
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
