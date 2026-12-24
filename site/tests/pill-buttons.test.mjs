import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, frame as html, motion, outsideMedia, blocks } from './source.mjs';
import { declared } from './css.mjs';
import { ratio } from './colour.mjs';

const tag = (cls) => html.match(new RegExp(`<(?:a|button|summary)[^>]*class="(?:[^"]* )?${cls}(?: [^"]*)?"[^>]*>`, 'g')) ?? [];
const base = (sel) => declared(sel, outsideMedia);
const hover = blocks(css, '@media (hover:hover)').join('\n');

const JOIN = 'linear-gradient(rgb(237,244,255) 0%,rgb(214,231,255) 18%,rgb(162,199,255) 50%,rgb(153,203,248) 80%,rgb(162,210,247) 100%)';
const ALARM = 'linear-gradient(rgb(251,251,251) 0%,rgb(237,237,237) 42%,rgb(228,228,228) 100%)';

test('every pill has the heyclicky shape: 40px tall, padding 0 20 1 16, a full capsule, 18px at weight 500, tracking -0.54px, black text with a soft white text shadow, a 0 10 24 lift', () => {
  const pill = base('.glossy');
  assert.equal(pill.height, '40px');
  assert.equal(pill.padding, '0 20px 1px 16px');
  assert.equal(pill['border-radius'], '999px');
  assert.equal(pill.position, 'relative');
  assert.match(pill.font, /^500 (18px|1\.125rem)\//);
  assert.equal(pill['letter-spacing'], '-.54px');
  assert.equal(pill.color, '#000');
  assert.equal(pill['text-shadow'], '0 2px 2px rgba(255,255,255,.8)');
  assert.equal(pill['box-shadow'], '0 10px 24px rgba(0,0,0,.12)');
  assert.equal(pill['text-decoration'], 'none');
  assert.equal(pill.display, 'inline-flex', 'inline so a lone pill is as wide as its words, never stretched');
  assert.equal(pill['align-items'], 'center');
  assert.equal(pill['justify-content'], 'center');
});

test('the join pill is the five stop blue with a deep indigo border, the alarm pill is white to light grey with a grey border', () => {
  const alarm = base('.glossy');
  assert.equal(alarm.background, ALARM);
  assert.equal(alarm.border, '1px solid rgb(98,98,98)');
  const join = declared('.glossy.button-main', outsideMedia);
  assert.equal(join.background, JOIN);
  assert.equal(join['border-color'], 'rgb(34,24,152)');
});

test('the blue is on every join, the grey on everything else, one rule', () => {
  assert.match(outsideMedia, /\.glossy\.button-main,\.glossy\.nav-join,\.glossy\.join-now\{/);
  for (const cls of ['button-main', 'nav-join', 'join-now', 'start', 'ring-btn', 'song']) assert.ok(tag(cls).length >= 1, `${cls} is on the page`);
});

test('the two layers inside every pill are the measured ones: a screen blended inner rim and a colour burn bottom band, each a full capsule that takes no tap', () => {
  for (const [sel, shadow, blend] of [['.glossy::before', 'inset 0 -15px 2px -12px rgba(255,255,255,.25)', 'screen'], ['.glossy::after', 'inset 0 -8px 0 4px rgb(179,179,179)', 'color-burn']]) {
    const layer = base(sel);
    assert.equal(layer.content, '""');
    assert.equal(layer.position, 'absolute');
    assert.equal(layer.inset, '0');
    assert.equal(layer['border-radius'], 'inherit');
    assert.equal(layer['pointer-events'], 'none');
    assert.equal(layer['box-shadow'], shadow, sel);
    assert.equal(layer['mix-blend-mode'], blend, sel);
  }
});

test('the gloss band is 12px tall, 3px down and 12px in from each side, white .95 at the top, .5 in the middle, .04 at the bottom, a CSS gradient, and the words sit above it', () => {
  const strip = base('.pill-shine');
  assert.deepEqual([strip.position, strip.top, strip.left, strip.right, strip.height, strip['border-radius'], strip['pointer-events']], ['absolute', '3px', '12px', '12px', '12px', '999px', 'none']);
  assert.equal(strip.background, 'linear-gradient(rgba(255,255,255,.95),rgba(255,255,255,.5),rgba(255,255,255,.04))');
  assert.equal(strip['z-index'], '-1', 'under the words, over the pill colour');
  assert.equal(base('.glossy').isolation, 'isolate', 'so the band sits inside the pill, not behind it');
  assert.doesNotMatch(css, /url\([^)]*gloss/);
  const pills = html.match(/<(?:a|button)[^>]*class="[^"]*\bglossy\b[^"]*"[^>]*>(?:<i class="pill-shine" aria-hidden="true"><\/i>)?/g);
  assert.equal(pills.length, 10);
  for (const p of pills) assert.match(p, /<i class="pill-shine" aria-hidden="true"><\/i>$/, p);
});

test('a transparent hit area reaches 44px tall: the pill is 40px to look at and 2px more above and below to tap', () => {
  const tap = base('.pill-shine::after');
  assert.equal(tap.content, '""');
  assert.equal(tap.position, 'absolute');
  assert.equal(tap.inset, '-6px -13px -26px');
  assert.equal(tap['pointer-events'], 'auto');
  assert.equal(tap.background, undefined, 'it paints nothing');
});

test('every pill is set in Inter with the heyclicky stack, and Figtree stays everywhere else', () => {
  assert.equal(base('.glossy').font.endsWith('Inter,-apple-system,BlinkMacSystemFont,sans-serif'), true);
  assert.match(css, /@font-face\{font-family:Inter;src:url\(fonts\/Inter-500\.woff2\) format\("woff2"\);font-weight:500;font-display:swap\}/);
  assert.doesNotMatch(css, /font-family:Inter[^}]*italic/);
});

test('hover dims a pill to .8 and a press scales it to .97, eased .12s and .15s, only when the device hovers and motion is allowed', () => {
  assert.equal(declared('.glossy:not(:disabled):hover', hover).opacity, '.8');
  assert.equal(declared('.glossy:active', motion).transform, 'scale(.97)');
  assert.equal(declared('.glossy', motion).transition, 'transform .12s,opacity .15s');
  assert.equal(declared('.glossy:active', outsideMedia).transform, undefined, 'no press motion for reduced motion');
  assert.equal(declared('.glossy', outsideMedia).transition, undefined);
  assert.ok(!/animation/.test(JSON.stringify([declared('.glossy'), declared('.glossy', motion), declared('.glossy:active', motion)])), 'no pulse, no blink');
});

test('the hero pills are never stretched: no grow on any pill in the join row at any width', () => {
  assert.equal(declared('.join-row .glossy')['flex'], '0 0 auto');
  assert.equal((css.match(/\.join-row \.glossy\{/g) || []).length, 1, 'one rule, not repeated per width');
});

test('black text holds 4.5 to 1 on every stop of both gradients', () => {
  const stops = [...(JOIN + ALARM).matchAll(/rgb\((\d+),(\d+),(\d+)\)/g)].map((m) => [m[1], m[2], m[3]].map(Number));
  assert.equal(stops.length, 8);
  for (const s of stops) assert.ok(ratio([0, 0, 0], s) >= 4.5, s.join());
});

test('every pill on the page wears the one class: ten of them, and none is also a square bevel', () => {
  const all = [...new Set([...tag('glossy'), ...tag('nav-join'), ...tag('start'), ...tag('join-now'), ...tag('ring-btn')])];
  assert.equal(all.length, 8, 'eight different tags: both founder notes and the updates window share one join pill tag, each song pill has its own track');
  for (const t of all) {
    assert.match(t, /class="[^"]*\bglossy\b/, t);
    assert.doesNotMatch(t, /\bbevel\b/, t);
  }
});
