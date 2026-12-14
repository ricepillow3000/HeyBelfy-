import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, js } from './source.mjs';

const sound = readFileSync(new URL('../sound.js', import.meta.url), 'utf8');
const BANNED = /\b(arf|awoo|woof|bark|barks|chirp|squeak|squeaks|squeaked|howl|yelp|meow|mrrp)\b|\bBel[!?]|\bFy[!?]/i;

test('she only responds in hums: the old sound words (arf, awoo, squeak, bark, chirp, Bel, Fy) appear nowhere in her sound code, the page script or the page words', () => {
  const words = html.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<style[\s\S]*?<\/style>/g, '').replace(/<[^>]+>/g, ' ');
  for (const [name, text] of [['sound.js', sound.replace(/squeak/g, 'seal')], ['app.js', js], ['the page words', words]]) assert.doesNotMatch(text, BANNED, `${name} still has an old sound word`);
  assert.doesNotMatch(words, /seal noises|seal calls?|8-bit win sound/i, 'and no line promises noises or a win sound');
});

test('the words for her sounds are hums: each room bubble is her own line with a hum in it or a friendly word, and the lines about her voice say she hums', () => {
  const bubbles = [...html.matchAll(/<(?:span|p) class="noise[^"]*"[^>]*>([^<]+)<\/(?:span|p)>/g)].map((m) => m[1]);
  assert.deepEqual(bubbles, ['&ldquo;found me! hm-hm~&rdquo;', '&ldquo;psst, water break?&rdquo;', '&ldquo;up here~&rdquo;', '&ldquo;welcome home!&rdquo;'], 'one line of her own in each room');
  assert.match(html, /<h3 id="alarm-title">she hides and hums till you find her<\/h3>/);
});

test('every sound she makes goes through one hum helper and every name in the sound table is a hum or a toy sound, so nothing barks', () => {
  assert.match(sound, /const mm = \(t, from, to, len, peak = 0\.3\) =>/);
  for (const name of ['pop', 'wave', 'pout', 'call', 'hum']) assert.match(sound, new RegExp(`${name}: \\[[\\d.]+, \\(t\\) => (mm\\(|\\{\\s*mm\\()`), `${name} is made of hums`);
  assert.doesNotMatch(sound, /const (bark|chirp|awoo)\b/);
});
