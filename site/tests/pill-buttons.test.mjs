import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css, motion, outsideMedia, blocks } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';
import { palette, ratio, resolve } from './colour.mjs';

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const small = { 'confirm.html': ['yes, that&#39;s me', 'back home'], 'privacy.html': ['back home'], 'terms.html': ['back home'] };
const pillsOn = (text) => [...text.matchAll(/<(a|button)\b[^>]*class="([^"]*\bglossy\b[^"]*)"[^>]*>([\s\S]*?)<\/\1>/g)].map(([whole, , cls, inside]) => ({ whole, cls: cls.split(' '), inside }));
const pills = Object.keys(small).flatMap((page) => pillsOn(read(page)));
const base = (sel) => declared(sel, outsideMedia);
const hover = blocks(css, '@media (hover:hover)').join('\n');

const JOIN = 'linear-gradient(rgb(237,244,255) 0%,rgb(214,231,255) 18%,rgb(162,199,255) 50%,rgb(153,203,248) 80%,rgb(162,210,247) 100%)';
const ALARM = 'linear-gradient(rgb(251,251,251) 0%,rgb(237,237,237) 42%,rgb(228,228,228) 100%)';

test('every pill has the heyclicky shape: 40px tall, padding 0 20 1 16, a full capsule, 18px at normal weight with no squeezed letters (John 2026-12-27: the Windows 98 font, only normal and bold), black text with a soft white text shadow, a 0 10 24 lift', () => {
  const pill = base('.glossy');
  assert.equal(pill.height, '40px');
  assert.equal(pill.padding, '0 20px 1px 16px');
  assert.equal(pill['border-radius'], '999px');
  assert.equal(pill.position, 'relative');
  assert.equal(pill.font, '400 1.125rem/27px var(--sans)');
  assert.equal(pill['letter-spacing'], undefined);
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

test('John 2026-12-27: the front page wears his drawings, so the pills live only on the small pages: a blue yes on confirm, a grey back home everywhere, one rule, and none is also a square bevel', () => {
  assert.deepEqual(pillsOn(html), []);
  for (const [page, words] of Object.entries(small)) assert.deepEqual(pillsOn(read(page)).map((p) => p.inside.replace(/<[^>]+>/g, '')), words, page);
  for (const p of pills) assert.deepEqual(p.cls, ['glossy', 'button', p.whole.startsWith('<button') ? 'button-main' : 'button-soft'], p.whole);
  assert.deepEqual(rulesIn(outsideMedia).flatMap((r) => r.sels).filter((s) => /^\.glossy\./.test(s)), ['.glossy.button-main'], 'only the blue one has a look of its own');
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
  assert.equal(pills.length, 4);
  for (const p of pills) assert.match(p.inside, /^<i class="pill-shine" aria-hidden="true"><\/i>[^<]+$/, p.whole);
});

test('a transparent hit area reaches 44px tall: the pill is 40px to look at and 2px more above and below to tap', () => {
  const tap = base('.pill-shine::after');
  assert.equal(tap.content, '""');
  assert.equal(tap.position, 'absolute');
  assert.equal(tap.inset, '-6px -13px -26px');
  assert.equal(tap['pointer-events'], 'auto');
  assert.equal(tap.background, undefined, 'it paints nothing');
});

test('John 2026-12-27: every pill is set in the one page font', () => {
  assert.equal(base('.glossy').font.endsWith('var(--sans)'), true);
});

test('hover dims a pill to .8 and a press scales it to .97, eased .12s and .15s, only when the device hovers and motion is allowed', () => {
  assert.equal(declared('.glossy:not(:disabled):hover', hover).opacity, '.8');
  assert.equal(declared('.glossy:active', motion).transform, 'scale(.97)');
  assert.equal(declared('.glossy', motion).transition, 'transform .12s,opacity .15s');
  assert.equal(declared('.glossy:active', outsideMedia).transform, undefined, 'no press motion for reduced motion');
  assert.equal(declared('.glossy', outsideMedia).transition, undefined);
  assert.ok(!/animation/.test(JSON.stringify([declared('.glossy'), declared('.glossy', motion), declared('.glossy:active', motion)])), 'no pulse, no blink');
});

test('a drawn button presses to .97 in .12s and tips a little under a mouse, only when motion is allowed and never while it is busy', () => {
  assert.equal(declared('.drawn:active', motion).scale, '.97');
  assert.equal(declared('.drawn', motion).transition, 'rotate .2s var(--spring),scale .12s');
  assert.match(motion, /@media \(hover:hover\)\{\.drawn:not\(:disabled\):hover\{rotate:-1\.5deg\}\}/);
  assert.doesNotMatch(css.replace(motion, ''), /\.drawn(?::active|:not\(:disabled\):hover)/, 'no press motion for reduced motion');
  assert.equal(declared('.drawn:disabled').cursor, 'wait');
});

test('the drawn buttons are never stretched: no grow in the join row at any width, the picture keeps its shape, and the row styles no button that is not there', () => {
  for (const rem of [20, 23.4, 48, 90]) {
    assert.equal(declaredAt('.drawn', rem).flex, '0 0 auto', `${rem}rem`);
    assert.equal(declaredAt('.join-row .drawn', rem).flex, undefined, `${rem}rem`);
    assert.deepEqual([declaredAt('.drawn img', rem).width, declaredAt('.drawn img', rem).height], ['100%', 'auto']);
  }
  const inRow = [...new Set([...css.matchAll(/\.join-row \.([\w-]+)/g)].map((m) => m[1]))];
  const row = html.match(/<div class="join-row">[\s\S]*?<\/div>/)[0];
  assert.deepEqual(inRow.filter((c) => !new RegExp(`class="(?:[^"]* )?${c}[ "]`).test(row)), [], 'dead rules in the join row');
});

test('black text holds 4.5 to 1 on every stop of both gradients', () => {
  const stops = [...(JOIN + ALARM).matchAll(/rgb\((\d+),(\d+),(\d+)\)/g)].map((m) => [m[1], m[2], m[3]].map(Number));
  assert.equal(stops.length, 8);
  for (const s of stops) assert.ok(ratio([0, 0, 0], s) >= 4.5, s.join());
});

test('the ink in every drawn button holds 4.5 to 1 on the colour inside its lines, and the handwriting on the see the alarm link holds it on the desk and on the page, light and dark', () => {
  const art = [...new Set([...html.matchAll(/class="drawn[^"]*"[^>]*><img src="(img\/[\w-]+\.svg)"/g)].map((m) => m[1]))];
  assert.equal(art.length, 9);
  for (const file of art) {
    const fills = [...new Set([...read(file).matchAll(/fill="(#[0-9A-F]{6})"/g)].map((m) => m[1]))];
    assert.equal(fills.length, 2, `${file} is one ink on one colour`);
    assert.ok(ratio(...fills.map((f) => resolve(f))) >= 4.5, `${file}: ${fills.join(' on ')}`);
  }
  for (const mode of ['light', 'dark']) for (const [ink, behind] of [['--lit', '--desk'], ['--words', '--page']]) assert.ok(ratio(resolve(`var(${ink})`, palette(mode)), resolve(`var(${behind})`, palette(mode))) >= 4.5, `${mode}: ${ink} on ${behind}`);
});
