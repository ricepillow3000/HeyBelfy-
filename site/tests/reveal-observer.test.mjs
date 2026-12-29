import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, js } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

test('the hero intro rises 8px, not 22, so it reads as a soft arrival', () => {
  assert.match(css, /@keyframes enter\{from\{opacity:0;translate:0 8px\}\}/);
});

test('the page never jumps under a finger: her bubble has the shape of her drawing from the start, and the moving time machine takes the very spot and size of its picture', () => {
  const [, w, h] = html.match(/<span class="logo-body">\s*<svg[^>]*viewBox="\S+ \S+ (\S+) (\S+)"/);
  assert.equal(declared('.win-logo')['aspect-ratio'], `${w}/${h}`);
  assert.equal(declared('.time-machine>*')['grid-area'], '1/1', 'the picture and the canvas share one cell');
  for (const rem of [20, 23.4, 48, 64, 80, 90, 120]) {
    const [img, canvas] = ['img', 'canvas'].map((tag) => declaredAt(`.time-machine ${tag}`, rem));
    assert.ok(img.width && img.height, `${rem}rem: the picture has a size`);
    assert.deepEqual([canvas.width, canvas.height], [img.width, img.height], `${rem}rem`);
  }
});

test('app.js still has no timers and no smooth wheel', () => {
  assert.doesNotMatch(js, /setTimeout|setInterval|requestAnimationFrame/);
});

test('there is no hero seal canvas any more: the smooth seal is a plain svg', () => {
  assert.doesNotMatch(css, /canvas\.hero-seal/);
});
