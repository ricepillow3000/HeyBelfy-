import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const css = readFileSync(new URL('../style.css', import.meta.url), 'utf8');

test('John decided she floats, so the big top line says so', () => {
  assert.match(html, /<h1 id="hero-title">a floating robot seal that keeps you company<\/h1>/);
});

test('the alarm teases kindly instead of shaming', () => {
  assert.doesNotMatch(html, /doing it wrong/i, 'Belfy never shames anyone');
});

test('the page stays short: no lonely last words in the title', () => {
  assert.match(css, /(^|})h1[^{]*\{[^}]*text-wrap:balance/m, 'balance the title so "on" never sits alone on a line');
});
