import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { html, css, js } from './source.mjs';

test('the page shows at once: no boot class, no dark cover, no boot canvas, and the script never loads crt.riv', () => {
  assert.doesNotMatch(html, /booting/);
  assert.doesNotMatch(css, /booting|crt-boot|--boot-|@keyframes unhide/);
  assert.doesNotMatch(js, /crt\.riv|crt-boot|booting|PowerOn/);
  assert.equal(existsSync(new URL('../rive/crt.riv', import.meta.url)), false);
});
