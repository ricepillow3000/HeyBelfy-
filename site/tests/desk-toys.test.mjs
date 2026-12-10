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

test('a little ocean gif window with Belfy swimming, top right', () => {
  const win = html.match(/<figure class="window float win-ocean"[\s\S]*?<\/figure>/)?.[0] ?? '';
  assert.ok(win, 'add <figure class="window float win-ocean">');
  assert.match(win, /ocean\.gif/, 'name the window ocean.gif');
  assert.match(win, /class="wave/, 'draw pixel waves');
  assert.match(win, /class="px-seal swimmer"/, 'put a swimming pixel seal in it');
  assert.match(css, /@keyframes swim/);
  assert.match(css, /@keyframes waves/);
});

test('glossy pill buttons like the reference, made without gradients', () => {
  assert.match(rule('.button'), /border-radius:\s*999px/, 'buttons are pills');
  assert.match(rule('.button'), /box-shadow:[^;]*inset 0 \.?\d/, 'a shiny top highlight from an inset shadow');
  assert.match(rule('.button-main'), /background:\s*var\(--pink\)/, 'main button is glossy pink so it pops on the navy desk');
  assert.doesNotMatch(css, /gradient\(/, 'no gradients');
});

test('a retro pixel cursor, with a pointing hand on links', () => {
  assert.match(rule('body'), /cursor:\s*url\("data:image\/svg\+xml[^"]+"\)\s*\d+\s+\d+,\s*auto/, 'pixel arrow cursor on the page');
  assert.match(css, /a,\s*button,\s*\.button,\s*label\.setting,\s*\.float\s*\{[^}]*cursor:\s*url\("data:image\/svg\+xml[^"]+"\)\s*\d+\s+\d+,\s*pointer/, 'pixel hand on things you can click');
});
