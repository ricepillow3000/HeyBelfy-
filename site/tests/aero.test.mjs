import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const win = html.match(/<figure class="window float win-aero"[\s\S]*?<\/figure>/)?.[0] ?? '';
const moving = css.match(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/)?.[0] ?? '';
const AERO = ['#2E7BEA', '#6FB4F5', '#BFE3FF', '#3FA34D', '#7ACB5A', '#2F6B3A', '#4A5D7E', '#8FA6C8', '#FF8A2A', '#FFD23F', '#FFB3D1', '#FFFFFF', '#141C33', '#FF9DB8', '#120C9E'];

test('our own aero.gif window, draggable and hidden from screen readers', () => {
  assert.ok(win, 'add <figure class="window float win-aero">');
  assert.match(win, /aero\.gif/, 'name the window aero.gif');
  assert.match(win, /^<figure class="window float win-aero" aria-hidden="true">/, 'it is decoration, so aria-hidden');
});

test('the aero scene: sky, clouds, city, hill, tree, bubbles, fish, glowing seal, Belfy buddies, butterfly and ball', () => {
  for (const part of ['sky', 'cloud', 'city', 'hill', 'tree', 'glow-seal', 'butterfly', 'ball']) assert.match(win, new RegExp(`class="${part}"`), `draw the ${part}`);
  assert.ok((win.match(/class="bubble"/g) || []).length >= 6, 'draw at least 6 bubbles');
  assert.ok((win.match(/class="fish"/g) || []).length >= 3, 'draw at least 3 fish');
  assert.equal((win.match(/class="buddy"/g) || []).length, 2, 'two Belfy buddies on the hill, our own mascot instead of a logo');
  assert.ok((win.match(/class="shine"/g) || []).length >= 6, 'white shine spots make things glossy');
  assert.doesNotMatch(win, /Gradient|<image|href="http/, 'drawn by us: no gradients, no outside pictures');
});

test('real aero colors stay inside aero.gif, from one short list', () => {
  const used = [...new Set([...win.matchAll(/#[0-9A-Fa-f]{6}/g)].map((m) => m[0].toUpperCase()))];
  assert.deepEqual(used.filter((c) => !AERO.includes(c)), [], 'aero.gif only uses the AERO list in aero.test.mjs');
  assert.ok(used.includes('#2E7BEA') && used.includes('#3FA34D'), 'sky blue and grass green, like the reference');
});

test('bubbles rise, clouds drift, fish swim, the butterfly flutters and the buddies bob, only when motion is welcome', () => {
  for (const [part, name] of [['bubble', 'rise'], ['cloud', 'drift'], ['fish', 'fish-swim'], ['butterfly', 'flutter'], ['buddy', 'bob']]) {
    assert.match(moving, new RegExp(`\\.${part}\\{[^}]*animation:\\s*${name}`), `.${part} moves with ${name}`);
    assert.match(css, new RegExp(`@keyframes ${name}\\{`), `add @keyframes ${name}`);
  }
});

test('the aero window starts inside the desk, so the first drag never makes it jump', () => {
  const desk = Number(css.match(/\.desk\{min-height:([\d.]+)rem/)[1]);
  const top = Number(css.match(/\.win-aero\{[^}]*top:([\d.]+)rem/)[1]);
  assert.ok(top + 13 <= desk, `aero.gif is about 13rem tall: keep its top at ${desk - 13}rem or less (it is ${top}rem)`);
});

test('parts with a start delay wait off stage, so nothing pops on page load', () => {
  for (const part of ['bubble', 'fish', 'cloud', 'buddy']) {
    if (!new RegExp(`class="${part}" style="animation-delay`).test(win)) continue;
    assert.match(moving, new RegExp(`\\.${part}\\{[^}]*animation:[^;}]*\\bboth\\b`), `.${part} has a delay: add both to its animation so it starts at the first frame`);
  }
});
