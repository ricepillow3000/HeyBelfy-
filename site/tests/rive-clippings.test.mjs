import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, statSync } from 'node:fs';

const at = (p) => new URL(p, import.meta.url);
const html = readFileSync(at('../index.html'), 'utf8');
const css = readFileSync(at('../style.css'), 'utf8');
const js = readFileSync(at('../app.js'), 'utf8');
const guard = js.indexOf("if (matchMedia('(prefers-reduced-motion: no-preference)').matches) {");
const seals = ['harp-pup', 'swim', 'rock'].map((n) => statSync(at(`../img/seal-${n}.png`)).size);
const rule = (sel) => (css.match(new RegExp(`(^|})\\s*${sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`, 'm')) || [])[2] || '';

test('the clippings Rive file holds the three pictures and little else: under the three pictures plus 14000 bytes, so no splash slips in', () => {
  assert.ok(existsSync(at('../rive/clippings.riv')), 'build rive/clippings with the local rive --publish and copy build/clippings.riv to site/rive/clippings.riv');
  const cap = seals.reduce((a, b) => a + b, 0) + 14000;
  assert.ok(statSync(at('../rive/clippings.riv')).size < cap, `the file is over ${cap} bytes: a font or the splash got packed in`);
});

test('clippings.riv is built from rive/clippings itself, with no font file packed in', () => {
  const scene = readFileSync(at('../../rive/clippings/scene.rml'), 'utf8');
  assert.doesNotMatch(scene, /<FontAsset\b/, 'the clippings need no font, a font in scene.rml packs 280000 bytes into the riv');
  const images = scene.match(/<ImageAsset [^>]*>/g) ?? [];
  assert.equal(images.length, 3, 'the three pictures, and nothing else, are packed in');
});

test('the clippings load only for people who allow motion, from my own folder, once, with the one shared player', () => {
  assert.ok(guard > 0, 'keep the reduced motion guard');
  assert.equal(js.split('rive/clippings.riv').length, 2, 'rive/clippings.riv is named once');
  assert.ok(js.indexOf('rive/clippings.riv') > guard, 'reduced motion never fetches the clippings');
  assert.equal(js.split('setWasmUrl(').length, 2, 'one wasm for everything');
  assert.equal(js.split("'vendor/rive/rive.js'").length, 2, 'one player script for everything');
});

test('the clippings are found by class, so every picture on the page is wired, and they load on phones too', () => {
  assert.equal([...html.matchAll(/<img class="clip"/g)].length, 3, 'three different photos, none shown twice');
  assert.match(js, /querySelectorAll\('img\.clip'\)/);
  const at80 = js.lastIndexOf("matchMedia('(min-width: 80rem)')", js.indexOf('rive/clippings.riv'));
  const toys = js.indexOf("riv('rive/desk.riv'");
  assert.ok(at80 > 0 && toys > at80, 'the desk toys sit behind the wide screen check');
  assert.ok(js.indexOf('rive/clippings.riv') > js.indexOf("querySelectorAll('svg.toy')"), 'the clippings are fetched after the toys, outside their block');
});

test('a swipe that starts on a clipping still scrolls a phone, a press selects nothing, and the browser never drags the picture', () => {
  assert.match(js, /isTouchScrollEnabled: true/);
  const stick = rule('.stick');
  assert.match(stick, /touch-action:pan-y/);
  assert.match(stick, /user-select:none/);
  assert.match(stick, /-webkit-user-select:none/);
  assert.match(stick, /-webkit-touch-callout:none/);
  for (const [img] of html.matchAll(/<img class="clip"[^>]*>/g)) assert.match(img, /draggable="false"/, `${img}: stop the browser dragging its own copy of the picture`);
});

test('a carried clipping can go anywhere: it takes the whole page, with the popover left plain and above everything', () => {
  const open = rule('.stick[popover]');
  for (const part of ['margin:0', 'padding:0', 'border:0', 'overflow:visible', 'background:none']) assert.ok(open.includes(part), `.stick[popover] needs ${part}`);
  assert.match(js, /showPopover\(\)/);
  assert.match(js, /popover = 'manual'/, 'a manual popover: nothing closes it behind my back');
});

test('the picture and css tape step aside once the artboard draws its own, and a lifted clipping with no animation still looks lifted', () => {
  assert.match(css, /\.stick\.rive-on::before\{[^}]*display:none/, 'the artboard draws its own tape');
  assert.match(css, /\.stick\.rive-on\{[^}]*scale:1[;}]/, 'the artboard carries its own 1.06 scale, so the css one steps aside');
  assert.match(css, /\.stick\.rive-on \.clip\{[^}]*opacity:0/, 'the picture stays as the hit area but is not drawn twice');
  assert.match(rule('.stick.lifted'), /scale:1\.06(;|$)/, 'lifted is a static 1.06 scale, the same as the carried animation, with no motion');
  assert.doesNotMatch(rule('.stick.lifted'), /shadow|transition|animation/, 'lifted has no shadow and no motion');
  assert.match(rule('.stick canvas'), /pointer-events:none/, 'the big transparent canvas never blocks the page under it');
  assert.match(rule('canvas.scrap'), /pointer-events:none/, 'a scrap never blocks the page either');
});

test('the page code has no timers, no comments and no gradients', () => {
  assert.doesNotMatch(js, /setTimeout|setInterval|requestAnimationFrame/);
  assert.doesNotMatch(js, /(^|\s)\/\/|\/\*/m);
  assert.doesNotMatch(js, /gradient\(/);
});
