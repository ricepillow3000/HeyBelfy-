import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, js } from './source.mjs';

const sound = readFileSync(new URL('../sound.js', import.meta.url), 'utf8');
const BANNED = /\b(arf|awoo|woof|bark|barks|chirp|squeak|squeaks|squeaked|howl|yelp|meow|mrrp)\b|\bBel[!?]|\bFy[!?]/i;

test('she only responds in hums: the old sound words (arf, awoo, squeak, bark, chirp, Bel, Fy) appear nowhere in her sound code, the page script or the page words', () => {
  const words = html.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<style[\s\S]*?<\/style>/g, '').replace(/<[^>]+>/g, ' ');
  for (const [name, text] of [['sound.js', sound], ['app.js', js], ['the page words', words]]) assert.doesNotMatch(text, BANNED, `${name} still has an old sound word`);
  assert.doesNotMatch(words, /seal noises|seal calls?|8-bit win sound/i, 'and no line promises noises or a win sound');
});

test('John 2026-12-30: the phone makes the noise in the mornings and she makes none, so that window says the phone rings and never that she hums, calls or wakes you with a sound (John 2026-12-23: the speech bubbles are gone, she never talks)', () => {
  const room = html.match(/<article class="tile tile-alarm[\s\S]*?<\/article>/)[0];
  assert.match(room, /<h3 id="alarm-title">you'd have to find her to stop it<\/h3>/);
  assert.doesNotMatch(room.replaceAll('<img', '\n<img'), /\bhums?\b|\bshe calls\b|\bhear\b/i);
});

test('every sound she makes goes through one hum helper and every name in the sound table is a hum or a toy sound, so nothing barks', () => {
  assert.match(sound, /const mm = \(t, from, to, len, peak = 0\.3\) =>/);
  assert.match(sound, /\bhum: \[[\d.]+, \(t\) => mm\(/, 'hum is made of hums');
  assert.doesNotMatch(sound, /\bcall\b/, 'John 2026-12-30: the phone rings now, so her alarm hum is gone');
  assert.doesNotMatch(sound, /const (bark|chirp|awoo)\b/);
});
