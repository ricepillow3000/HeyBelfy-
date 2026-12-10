import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, statSync } from 'node:fs';

const at = (p) => new URL(p, import.meta.url);
const html = readFileSync(at('../index.html'), 'utf8');
const css = readFileSync(at('../style.css'), 'utf8');
const js = readFileSync(at('../app.js'), 'utf8');
const guard = js.indexOf("if (matchMedia('(prefers-reduced-motion: no-preference)').matches) {");
const inGuard = js.slice(guard);

test('the desk Rive file is the paid export: under 10000 bytes, so no splash slips in', () => {
  assert.ok(existsSync(at('../rive/desk.riv')), 'export rive/desk with the local rive --publish and copy desk.riv to site/rive/desk.riv');
  assert.ok(statSync(at('../rive/desk.riv')).size < 10000, 'the file is too big, the splash version is much bigger');
});

test('the toys load only for people who allow motion, from my own folder, with one shared player', () => {
  assert.ok(guard > 0, 'keep the reduced motion guard');
  assert.match(inGuard, /rive\/desk\.riv/, 'the toys load inside the guard');
  assert.equal(js.split('rive/desk.riv').length, 2, 'rive/desk.riv is named once, and only inside the guard');
  assert.ok(js.indexOf('rive/desk.riv') > guard, 'reduced motion never fetches the desk file');
  assert.equal(js.split('setWasmUrl(').length, 2, 'one wasm for Belfy and every toy');
  assert.equal(js.split("'vendor/rive/rive.js'").length, 2, 'one player script for Belfy and every toy');
});

test('every toy on the page is wired: four svgs, found by class, not by name', () => {
  assert.equal([...html.matchAll(/<svg class="toy /g)].length, 4, 'four toys on the desk');
  assert.match(js, /querySelectorAll\('svg\.toy'\)/, 'wire every toy, not just the ones I remember');
});

test('a swipe that starts on a toy still scrolls a phone, and a hold opens no menu', () => {
  assert.match(js, /isTouchScrollEnabled: true/);
  const canvas = css.match(/canvas\.toy\{([^}]*)\}/)?.[1] ?? '';
  assert.match(canvas, /touch-action:pan-y/);
  assert.match(canvas, /user-select:none/);
  assert.match(canvas, /-webkit-touch-callout:none/);
});

test('the svg stays as the fallback: hidden after the swap, never removed, and the canvas shows only once loaded', () => {
  assert.match(css, /svg\.toy\.rive-on\{display:none\}/);
  assert.match(css, /\.toy\[hidden\]\{display:none\}/, 'a canvas that has not loaded takes no room');
  assert.doesNotMatch(js, /svg\.remove\(\)|svg\.replaceWith/, 'keep the svg');
  const swap = js.match(/svg\.classList\.add\('rive-on'\)/)?.index ?? -1;
  assert.ok(swap > js.indexOf('onLoad:'), 'the svg hides only after the file loaded');
});

test('desk.riv is built from rive/desk itself, with no font file packed in', () => {
  const scene = readFileSync(at('../../rive/desk/scene.rml'), 'utf8');
  const fonts = scene.match(/<FontAsset [^>]*>/g) ?? [];
  assert.ok(fonts.length > 0, 'the Sticker still names its font');
  for (const font of fonts) assert.doesNotMatch(font, /\bfile=/, 'a font file in scene.rml packs 280000 bytes into the riv, drop file= and rebuild site/rive/desk.riv');
});

test('phones never fetch the toys: they load only where the css shows them', () => {
  const shown = css.match(/@media \(min-width:(\d+rem)\)\{[^@]*?\n\s*\.toy\{display:block\}/)?.[1];
  assert.equal(shown, '80rem', 'the css shows the toys from 80rem');
  const loop = js.indexOf("querySelectorAll('svg.toy')");
  const query = js.lastIndexOf(`if (matchMedia('(min-width: ${shown})').matches) {`, loop);
  assert.ok(query > guard && loop > query, `wrap the toy loop in if (matchMedia('(min-width: ${shown})').matches)`);
  assert.ok(query > js.lastIndexOf("setWasmFallbackUrl(null);", loop), 'the Belfy canvas stays outside, she shows on phones');
});
