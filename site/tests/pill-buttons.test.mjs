import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, motion, outsideMedia, blocks } from './source.mjs';
import { declared } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const tag = (cls) => html.match(new RegExp(`<(?:a|button|summary)[^>]*class="(?:[^"]* )?${cls}(?: [^"]*)?"[^>]*>`, 'g')) ?? [];
const base = (sel) => declared(sel, outsideMedia);
const coarse = blocks(css, '@media (pointer:coarse)').join('\n');
const hover = blocks(css, '@media (hover:hover)').join('\n');

const AQUA = ['.glossy.button-main', '.glossy.nav-join', '.glossy.join-now'];

test('every pill has the measured shape: 44px tall, padding 0 20 1 16, a full capsule, 18px at weight 500, tracking -0.54px, black text with a white text shadow, a soft 0 10 24 lift', () => {
  const pill = base('.glossy');
  assert.equal(pill.height, '2.75rem');
  assert.equal(pill.padding, '0 20px 1px 16px');
  assert.equal(pill['border-radius'], '999px');
  assert.equal(pill.overflow, 'hidden');
  assert.equal(pill.position, 'relative');
  assert.equal(pill.gap, '10px');
  assert.equal(pill.font, '500 1.125rem/27px var(--sans)');
  assert.equal(pill['letter-spacing'], '-.54px');
  assert.equal(pill.color, '#000');
  assert.equal(pill['text-shadow'], '0 2px 2px rgba(255,255,255,.8)');
  assert.equal(pill['box-shadow'], '0 10px 24px rgba(0,0,0,.12)');
  assert.match(pill.border, /^1px solid /);
  assert.equal(pill.display, 'inline-flex', 'inline so a lone pill never stretches across a window');
});

test('the white pill is white to light grey with a 1px grey border, and the aqua pill is a five stop blue with a deep indigo border', () => {
  const white = base('.glossy');
  assert.equal(white.background, 'linear-gradient(rgb(251,251,251) 0%,rgb(237,237,237) 42%,rgb(228,228,228) 100%)');
  assert.equal(white.border, '1px solid rgb(98,98,98)');
  const aqua = declared('.glossy.button-main', outsideMedia);
  assert.equal(aqua.background, 'linear-gradient(rgb(237,244,255) 0%,rgb(214,231,255) 18%,rgb(162,199,255) 50%,rgb(153,203,248) 80%,rgb(162,210,247) 100%)');
  assert.equal(aqua['border-color'], 'rgb(34,24,152)');
});

test('the aqua pill is on every join and the white one on everything else', () => {
  const aqua = outsideMedia.match(/\.glossy\.button-main,\.glossy\.nav-join,\.glossy\.join-now\{/);
  assert.ok(aqua, 'one rule with the three join selectors');
  const kinds = { aqua: ['button-main', 'nav-join', 'join-now'], white: ['button-soft', 'start', 'ring-btn', 'song'] };
  for (const cls of kinds.aqua) assert.ok(tag(cls).length >= 1, `${cls} is on the page`);
  for (const cls of kinds.white) {
    assert.ok(tag(cls).length >= 1, `${cls} is on the page`);
    assert.ok(!AQUA.some((sel) => sel.endsWith(`.${cls}`)), `${cls} stays white`);
  }
});

test('the two layers inside every pill are the measured ones: a screen blended inner rim and a colour burn bottom band, each a full capsule that takes no tap', () => {
  for (const [sel, shadow, blend] of [['.glossy::before', 'inset 0 -15px 2px -12px rgba(255,255,255,.25)', 'screen'], ['.glossy::after', 'inset 0 -8px 0 4px rgb(179,179,179)', 'color-burn']]) {
    const layer = base(sel);
    assert.equal(layer.content, '""');
    assert.equal(layer.position, 'absolute');
    assert.equal(layer.inset, '0');
    assert.equal(layer['border-radius'], '999px');
    assert.equal(layer['pointer-events'], 'none');
    assert.equal(layer['box-shadow'], shadow, sel);
    assert.equal(layer['mix-blend-mode'], blend, sel);
  }
});

test('the gloss strip is a child of every pill, 12px tall, 4px down and 13px in from each side, bright white at the top fading to almost clear, drawn with a gradient', () => {
  const strip = base('.pill-shine');
  assert.deepEqual([strip.position, strip.top, strip.left, strip.right, strip.height, strip['border-radius'], strip['z-index'], strip['pointer-events']], ['absolute', '4px', '13px', '13px', '12px', '999px', '1', 'none']);
  const [top, bottom] = [...strip.background.matchAll(/rgba\(255,255,255,([\d.]+)\)/g)].map((m) => Number(m[1]));
  assert.ok(top >= 0.9 && bottom <= 0.15, `${top} down to ${bottom}`);
  assert.doesNotMatch(css, /url\([^)]*gloss/);
  const pills = html.match(/<(?:a|button)[^>]*class="[^"]*\bglossy\b[^"]*"[^>]*>(?:<i class="pill-shine" aria-hidden="true"><\/i>)?/g);
  assert.equal(pills.length, 8);
  for (const p of pills) assert.match(p, /<i class="pill-shine" aria-hidden="true"><\/i>$/, p);
});

test('hover dims a pill to .8 and a press scales it to .97, eased .12s and .15s, only when the device hovers and motion is allowed', () => {
  assert.equal(declared('.glossy:not(:disabled):hover', hover).opacity, '.8');
  assert.equal(declared('.glossy:active', motion).transform, 'scale(.97)');
  assert.equal(declared('.glossy', motion).transition, 'transform .12s,opacity .15s');
  assert.equal(declared('.glossy:active', outsideMedia).transform, undefined, 'no press motion for reduced motion');
  assert.equal(declared('.glossy', outsideMedia).transition, undefined);
});

test('the pill is 44px tall on every pointer so the tap rule holds with no touch rule, and the keyboard ring still shows, white on the taskbar', () => {
  assert.doesNotMatch(coarse, /\.glossy\{/, 'no separate touch height, the one height is already 44px');
  assert.match(declared(':focus-visible', outsideMedia).outline, /^2px dotted var\(--ink\)$/);
  const ring = declared('.taskbar .glossy:focus-visible', outsideMedia)['outline-color'];
  for (const bar of ['var(--edge)', 'var(--indigo)']) assert.ok(ratio(resolve(ring), resolve(bar)) >= 3, `${ring} on ${bar}`);
});

test('black text holds 4.5 to 1 on the lowest and the highest stop of both gradients', () => {
  const stops = [...css.matchAll(/linear-gradient\((rgb\([^)]*\) \d+%(?:,rgb\([^)]*\) \d+%)+)\)/g)].flatMap((m) => [...m[1].matchAll(/rgb\((\d+),(\d+),(\d+)\)/g)].map((c) => c.slice(1).map(Number)));
  assert.equal(stops.length, 8);
  for (const s of stops) assert.ok(ratio([0, 0, 0], s) >= 4.5, s.join());
});

test('every button on the page that is a pill wears the one class: eight of them, and none is also a square bevel', () => {
  const all = [...new Set([...tag('glossy'), ...tag('nav-join'), ...tag('start'), ...tag('join-now'), ...tag('ring-btn')])];
  assert.equal(all.length, 7, 'seven different tags, the join form twice');
  for (const t of all) {
    assert.match(t, /class="[^"]*\bglossy\b/, t);
    assert.doesNotMatch(t, /\bbevel\b/, t);
  }
});
