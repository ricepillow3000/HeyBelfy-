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

test('glossy Aqua pills like heyclicky, built without gradients or their image', () => {
  const b = rule('.button');
  assert.match(b, /border-radius:\s*999px/, 'pill shape');
  assert.match(b, /box-shadow:[^;]*0 0 0 1px/, 'a thin 1px outline ring, like heyclicky');
  assert.match(b, /text-shadow:\s*0 2px 2px rgba\(255,255,255,\.8\)/, 'the soft white text shadow');
  assert.match(b, /box-shadow:[^;]*inset 0 -[^;]*rgba\(255,255,255/, 'a light glow at the bottom');
  assert.match(b, /box-shadow:[^;]*0 10px 24px rgba\(20,28,51,\.12\)/, 'the soft drop shadow');
  const shine = rule('.button::before');
  assert.match(shine, /border-radius:\s*999px/, 'the shine is a pill too');
  assert.match(shine, /background:\s*rgba\(255,255,255,\.\d+\)/, 'a white shine on the top half');
  assert.match(shine, /pointer-events:\s*none/);
  assert.match(rule('.button-main'), /background:\s*color-mix\(in srgb,var\(--sea\) \d+%,var\(--white\)\)/, 'main button is a light Belfy blue, like the mac button');
  assert.match(rule('.button-main'), /box-shadow:[^;]*0 0 0 1px var\(--navy\)/, 'with a deep navy outline ring');
  assert.match(rule('.button-main:active'), /0 0 0 1px var\(--navy\)/, 'and keeps it when pressed');
  assert.match(rule('.button-soft'), /background:\s*color-mix\(in srgb,var\(--ink\) (\d+)%,var\(--white\)\)/, 'second button is a silver grey, like the windows button');
  assert.ok(+rule('.button-soft').match(/var\(--ink\) (\d+)%/)[1] >= 8, 'grey enough to read as silver, not white');
  assert.match(rule('.button-soft:active'), /0 0 0 1px color-mix\(in srgb,var\(--ink\) 72%,var\(--white\)\)/, 'silver pill keeps its own ring when pressed');
  assert.ok(css.indexOf('.button-soft:active{') > css.indexOf('.button:active{'), 'put .button-soft:active after .button:active so its ring wins');
  assert.match(rule('.button-soft'), /box-shadow:[^;]*0 0 0 1px color-mix\(in srgb,var\(--ink\) (7\d|8\d)%,var\(--white\)\)/, 'with a darker grey outline ring');
  assert.ok(css.indexOf('.button-main:active{') > css.indexOf('.button:active{'), 'put .button-main:active after .button:active so its ring wins');
  assert.match(rule('.button:active'), /transform:\s*scale\(\.97\)/, 'presses down a little');
  assert.match(rule('.button'), /z-index:\s*0/, 'z-index:0 on .button keeps the shine above the button color');
  assert.doesNotMatch(css, /\.button(-main)?:hover\s*\{/, 'hover with .button:not(:disabled):hover so a sending button stays still');
  assert.doesNotMatch(css, /gradient\(|btn-gloss|heyclicky\.com/, 'no gradients and nothing taken from heyclicky');
});

test('a retro pixel cursor, with a pointing hand on links', () => {
  assert.match(rule('body'), /cursor:\s*url\("data:image\/svg\+xml[^"]+"\)\s*\d+\s+\d+,\s*auto/, 'pixel arrow cursor on the page');
  assert.match(css, /a,\s*button,\s*\.button,\s*label\.setting,\s*\.float\s*\{[^}]*cursor:\s*url\("data:image\/svg\+xml[^"]+"\)\s*\d+\s+\d+,\s*pointer/, 'pixel hand on things you can click');
});
