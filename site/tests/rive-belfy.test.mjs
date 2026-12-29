import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { createHash } from 'node:crypto';

const at = (p) => new URL(p, import.meta.url);
const html = readFileSync(at('../index.html'), 'utf8');
const css = readFileSync(at('../style.css'), 'utf8');
const js = readFileSync(at('../app.js'), 'utf8');

test('the site ships only the Rive files it plays, each fetched once by app.js: no old Belfy file is left behind', () => {
  const asked = [...js.matchAll(/'rive\/([\w-]+\.riv)'/g)].map((m) => m[1]).sort();
  assert.deepEqual(asked, ['clippings.riv', 'room.riv']);
  assert.deepEqual(readdirSync(at('../rive')).sort(), asked);
});

test('the Rive player is the untouched @rive-app/webgl2 2.59.0, byte for byte, and git never rewrites it', () => {
  const sha = (p) => createHash('sha256').update(readFileSync(at(p))).digest('hex');
  assert.equal(sha('../vendor/rive/rive.js'), 'ad37f284f21a839fc1fed0b261fcf236b0cdfd07b98cdfe23d476a3f4db0ea4a', 're-copy rive.js unmodified from npm @rive-app/webgl2 2.59.0, and update the pin in the vault gates.json too');
  assert.equal(sha('../vendor/rive/rive.wasm'), 'fcd99094e3a8f90af38366f21a8ab34fc2d68e89a4f0b405cee6fd5b259217c7', 're-copy rive.wasm unmodified from npm @rive-app/webgl2 2.59.0, and update the pin in the vault gates.json too');
  assert.match(readFileSync(at('../../.gitattributes'), 'utf8'), /^site\/vendor\/\*\* -text$/m, 'keep git from changing line endings in the vendored player');
});

test('the player and its wasm live on my own site, with the MIT note beside them', () => {
  assert.ok(existsSync(at('../vendor/rive/rive.js')), 'site/vendor/rive/rive.js');
  assert.ok(existsSync(at('../vendor/rive/rive.wasm')), 'site/vendor/rive/rive.wasm');
  assert.match(readFileSync(at('../vendor/rive/LICENSE'), 'utf8'), /MIT License[\s\S]*Permission is hereby granted/);
});

test('the player loads only for people who allow motion, and after the page is up', () => {
  assert.doesNotMatch(html, /vendor\/rive/, 'no script tag in the html, so nothing blocks the hero text');
  assert.match(js, /^if \(matchMedia\('\(prefers-reduced-motion: no-preference\)'\)\.matches\) \{$/m, 'reduced motion never fetches the player');
  assert.match(js, /if \(document\.readyState === 'complete'\) startRive\(\);\s*else addEventListener\('load', startRive\);/, 'wait for the page to finish first');
  assert.match(js, /\.src = 'vendor\/rive\/rive\.js'/, 'the player comes from my own folder');
});

test('the runtime never reaches for a CDN', () => {
  assert.match(js, /RuntimeLoader\.setWasmUrl\('vendor\/rive\/rive\.wasm'\)/, 'wasm from my own folder');
  assert.match(js, /RuntimeLoader\.setWasmFallbackUrl\(null\)/, 'no jsdelivr fallback');
  assert.doesNotMatch(js, /https?:\/\//, 'no outside address in app.js');
});

test('every Rive piece draws on a sharp canvas that resizes, lets a finger scroll, and stays out of the way of a screen reader', () => {
  assert.doesNotMatch(js, /stateMachines:/, 'stateMachines is deprecated and warns on every load');
  assert.match(js, /autoBind: true/, 'the clippings need the view model bound');
  assert.match(js, /isTouchScrollEnabled: true/, 'without it the runtime blocks page scroll on a phone swipe');
  assert.match(js, /onLoad:/, 'swap the picture only once the file loaded');
  assert.match(js, /const width = Math\.round\(\(canvas\.offsetWidth - \(parseFloat\(pad\.paddingLeft\) \|\| 0\) \* 2\) \* devicePixelRatio\)/, 'size from the unrotated box, less its hit padding, times devicePixelRatio, never getBoundingClientRect');
  assert.match(js, /new ResizeObserver/, 'resize with the window');
  assert.match(js, /setAttribute\('aria-hidden', 'true'\)/, 'the canvas is decoration, the picture keeps the name');
});

test('her drawing fills the bubble uncropped, and holding her on a phone selects nothing and opens no menu', () => {
  const bubble = css.match(/\n\.win-logo\{([^}]*)\}/)?.[1] ?? '';
  const drawing = css.match(/\n\.logo-body,\.logo-body svg\{([^}]*)\}/)?.[1] ?? '';
  assert.match(drawing, /display:block;width:100%;height:auto/);
  assert.doesNotMatch(bubble + drawing, /overflow:hidden|clip-path/);
  assert.match(bubble, /touch-action:none/, 'a hold or a pull on the bubble stays on the bubble, a swipe anywhere else still scrolls');
  assert.match(bubble, /;user-select:none/);
  assert.match(bubble, /-webkit-user-select:none/);
  assert.match(bubble, /-webkit-touch-callout:none/);
});

test('on a load error nothing changes: the swap happens inside onLoad only', () => {
  assert.equal((js.match(/onLoadError/g) || []).length, 0, 'no handler for the time machine or the clippings, the picture just stays');
  const before = js.slice(0, js.indexOf('onLoad:'));
  assert.doesNotMatch(before, /rive-on/, 'the class is only added once the file is ready');
});

test('nothing swims above or behind the title', () => {
  assert.doesNotMatch(html, /hero-swim/, 'no swimmer holder in the page');
  assert.doesNotMatch(css, /hero-swim/, 'no swimmer styles');
  assert.doesNotMatch(js, /'Swim'|hero-swim/, 'app.js plays no Swim artboard');
});
