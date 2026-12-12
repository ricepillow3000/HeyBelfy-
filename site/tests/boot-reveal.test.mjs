import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js, motion } from './source.mjs';
import { declared, rulesIn, keyframes } from './css.mjs';

test('the page starts black before the first paint, only when motion is allowed: a tiny head script adds booting, and the css that blacks the page lives in the no-preference block', () => {
  const head = html.slice(0, html.indexOf('</head>'));
  assert.match(head, /<script>if \(matchMedia\("\(prefers-reduced-motion:no-preference\)"\)\.matches\) document\.documentElement\.classList\.add\("booting"\)<\/script>\s*<script src="app\.js" defer>/, 'before app.js, so it runs before the first paint');
  assert.doesNotMatch(head, /setTimeout|setInterval|requestAnimationFrame/);
  const black = rulesIn(motion).filter((r) => r.sels.some((s) => s.startsWith('html.booting')));
  assert.deepEqual(black.map((r) => r.sels.join()), ['html.booting', 'html.booting body', 'html.booting .crt-boot']);
  assert.equal(declared('html.booting', motion).background, 'var(--ink)');
  assert.equal(declared('html.booting body', motion).visibility, 'hidden');
  assert.equal(declared('html.booting .crt-boot', motion).visibility, 'visible', 'the boot canvas is what you see while it is black');
  assert.doesNotMatch(css.replace(motion, ''), /booting/, 'reduced motion and no script never see the black');
});

test('the black can never stick: a css only failsafe unhides the page after 2.5 seconds even if no script runs, and the script lifts it on every way Rive can fail', () => {
  assert.equal(declared('html.booting body', motion).animation, 'unhide 0s linear var(--boot-cap) forwards');
  assert.deepEqual([declared(':root')['--boot-cap'], declared(':root')['--boot-need']], ['2500ms', '1500ms'], 'the cap and the time a boot needs are written once, in the css');
  assert.doesNotMatch(js, /\b2500\b|\b1500\b/, 'the script reads them, it never copies the numbers');
  assert.deepEqual(keyframes('unhide').map((f) => f.decls.visibility), ['visible']);
  assert.match(js, /const reveal = \(\) => \{\n\s*page\.classList\.remove\('booting'\);\n\s*decor\(\);\n\s*\};/);
  assert.match(js, /player\.onerror = reveal;/);
  assert.match(js, /onLoadError: reveal/);
  assert.match(js, /\}, \[\]\)\) reveal\(\);\s*\}, reveal\);/, 'a player that cannot be made, and a fetch of crt.riv that fails, both reveal');
  assert.match(js, /\(piece\) => \{\s*if \(!dark\(\)\) return reveal\(\), retire\(piece, glass\);[\s\S]*piece\.on\(rive\.EventType\.Advance, \(\) => \{\s*if \(shown\) return;\s*probe\.clearRect\(0, 0, 1, 1\);\s*probe\.drawImage\(glass, 0, 0, 1, 1\);\s*if \(probe\.getImageData\(0, 0, 1, 1\)\.data\[3\]\) shown = true, reveal\(\);/, 'the page is revealed only when a pixel of the boot canvas is really painted, and an early return lifts the black too');
  assert.match(js, /if \(typeof OffscreenCanvas === 'function' && !new OffscreenCanvas\(1, 1\)\.getContext\('webgl2'\)\) return reveal\(\);/, 'no WebGL: nothing is loaded and the page is shown');
  assert.doesNotMatch(js, /setTimeout|setInterval|requestAnimationFrame/, 'no timers in the script, the failsafe is css');
});

test('the toys, clippings and seals wait for the power-on to be over, so the glass shows its picture soonest: they start from reveal, once', () => {
  assert.match(js, /let started = false;\n\s*const decor = \(\) => \{\n\s*if \(started\) return;\n\s*started = true;/);
  assert.equal(js.split("riv('rive/desk.riv'").length, 2, 'named once, inside decor');
  assert.equal(js.split('decor()').length, 2, 'and it is called from reveal only');
});
