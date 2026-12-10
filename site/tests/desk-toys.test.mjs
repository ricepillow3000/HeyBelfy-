import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const js = read('app.js');
const rule = (sel) => (css.match(new RegExp(`(^|})\\s*${sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`, 'm')) || [])[2] || '';

test('desk toys you can drag around: folder, trash, seal ball, flip phone', () => {
  for (const toy of ['folder', 'trash', 'ball', 'phone']) {
    assert.match(html, new RegExp(`<svg class="toy toy-${toy} float"[^>]*aria-hidden="true"`), `add a draggable pixel ${toy} (class="toy toy-${toy} float")`);
  }
  assert.match(js, /querySelectorAll\('\.float'\)/, 'toys use the same drag code as the windows');
});

test('ocean.gif is just the ocean: no seal, and solid waves instead of thin dash rows', () => {
  const win = html.match(/<figure class="window float win-ocean"[\s\S]*?<\/figure>/)?.[0] ?? '';
  assert.ok(win, 'keep <figure class="window float win-ocean">');
  assert.match(win, /ocean\.gif/, 'name the window ocean.gif');
  assert.doesNotMatch(win, /px-seal|swimmer/, 'John: just the ocean, no seal in it');
  assert.doesNotMatch(css, /swimmer|@keyframes swim\b/, 'remove the swimmer styles too');
  const waves = [...win.matchAll(/<svg class="wave[\s\S]*?<\/svg>/g)].map((m) => m[0]);
  assert.equal(waves.length, 2, 'two wave layers');
  for (const w of waves) {
    const tall = [...w.matchAll(/height="(\d+)"/g)].slice(1).map((m) => Number(m[1]));
    assert.ok(tall.filter((h) => h >= 3).length >= 32, 'fill the water under each crest: thin 1 pixel rows look like em dashes');
  }
  assert.match(css, /@keyframes waves/);
});

test('no AI looking aero art anywhere', () => {
  assert.doesNotMatch(html, /win-aero|aero\.gif|class="aero/, 'John: remove the Frutiger Aero window');
  assert.doesNotMatch(css, /aero/, 'remove the aero styles');
});

test('plain retro buttons like the windows, not glossy pills', () => {
  const b = rule('.button');
  assert.match(b, /border-radius:\s*0/, 'square corners, like Win98');
  assert.match(b, /box-shadow:[^;]*inset -1px -1px[^;]*inset 1px 1px/, 'raised bevel edges, like the windows');
  for (const sel of ['.button', '.button-main', '.button:active', '.button-main:active']) {
    const shadow = rule(sel).match(/box-shadow:([^;]*)/)?.[1] ?? '';
    assert.doesNotMatch(shadow, /rgba|rem/, `${sel}: no soft glows or gloss, just 1px and 2px bevel lines`);
  }
  assert.match(rule('.button:active'), /box-shadow:[^;]*inset 1px 1px/, 'pressed buttons look sunk in');
  assert.match(rule('.button-main'), /box-shadow:\s*0 0 0 1px var\(--black\)/, 'the pink button keeps a 1px black frame, drawn with box-shadow');
  assert.match(rule('.button-main:active'), /box-shadow:\s*0 0 0 1px var\(--black\)/, 'the pink button keeps its frame when pressed');
  assert.ok(css.indexOf('.button-main:active{') > css.indexOf('.button:active{'), 'put .button-main:active after .button:active, or the general press rule wins and the frame vanishes');
  for (const [, body] of css.matchAll(/\.button[^{]*\{([^}]*)\}/g)) assert.doesNotMatch(body, /filter:|text-shadow/, 'no glow tricks on buttons');
  assert.doesNotMatch(css, /\.button(-main)?:hover\s*\{/, 'hover with .button:not(:disabled):hover so a sending button stays still');
  assert.doesNotMatch(css, /\.button[\w-]*(:not\([^)]*\))?:hover[^{]*\{[^}]*transform/, 'no floaty hover lift');
  assert.doesNotMatch(css, /gradient\(/, 'no gradients');
});

test('a retro pixel cursor, with a pointing hand on links', () => {
  assert.match(rule('body'), /cursor:\s*url\("data:image\/svg\+xml[^"]+"\)\s*\d+\s+\d+,\s*auto/, 'pixel arrow cursor on the page');
  assert.match(css, /a,\s*button,\s*\.button,\s*label\.setting,\s*\.float\s*\{[^}]*cursor:\s*url\("data:image\/svg\+xml[^"]+"\)\s*\d+\s+\d+,\s*pointer/, 'pixel hand on things you can click');
});
