import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, js, rule } from './source.mjs';

test('the hero intro rises 8px, not 22, so it reads as a soft arrival', () => {
  assert.match(css, /@keyframes enter\{from\{opacity:0;translate:0 8px\}\}/);
});

test('the hero art stays out of the layout until Rive has drawn it, so the page never jumps under a finger', () => {
  assert.match(rule('.logo-body canvas[hidden]'), /display:none/);
});

test('app.js still has no timers and no smooth wheel', () => {
  assert.doesNotMatch(js, /setTimeout|setInterval|requestAnimationFrame/);
});

test('there is no hero seal canvas any more: the smooth seal is a plain svg', () => {
  assert.doesNotMatch(css, /canvas\.hero-seal/);
});
