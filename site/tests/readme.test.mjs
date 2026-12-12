import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const css = readFileSync(new URL('../style.css', import.meta.url), 'utf8');
const text = html.replace(/<script[\s\S]*?<\/script>/g, '').replace(/<style[\s\S]*?<\/style>/g, '').replace(/<[^>]+>/g, ' ');
const readme = html.match(/<section id="readme"[\s\S]*?<\/section>/)?.[0] ?? '';

test('no promise about floating: no "float" in what people read', () => {
  assert.doesNotMatch(text, /\bfloat(s|ing)?\b/i, 'her shape is not decided, so no "float", "floats" or "floating" in what people read');
  assert.doesNotMatch(html.slice(0, html.indexOf('</head>')), /floating/i, 'nor in the tab title or the Google description');
});

test('the alarm teases kindly instead of shaming', () => {
  assert.doesNotMatch(html, /doing it wrong/i, 'Belfy never shames anyone');
});

test('the page stays short: no lonely last words in the title', () => {
  assert.match(css, /(^|})h1[^{]*\{[^}]*text-wrap:balance/m, 'balance the title so "on" never sits alone on a line');
});
