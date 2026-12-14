import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html } from './source.mjs';

const plain = (s) => s.replace(/<[^>]+>/g, '').replace(/&#39;/g, "'").replace(/&amp;/g, '&');

test('the hero lede says she is not out yet and that joining means you hear first, and keeps the night light line', () => {
  const lede = plain(html.match(/<p class="lede">([\s\S]*?)<\/p>/)[1]);
  assert.match(lede, /night light left on in the next room\./);
  assert.match(lede, /she's not out yet, so join the list and you'll hear first\.$/);
  assert.doesNotMatch(lede, /\u2014/);
});
