import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html } from './source.mjs';

const at = (p) => new URL(`../${p}`, import.meta.url);

test('each downloaded asset has its licence file next to it', () => {
  for (const name of ['figtree', 'pixelify', 'geistmono']) assert.match(readFileSync(at(`licenses/OFL-${name}.txt`), 'utf8'), /SIL OPEN FONT LICENSE Version 1\.1/);
});

test('the credits say the pixel art is hand drawn and thank each font maker, with no stock icon set left to credit', () => {
  assert.match(html, /pixel art: hand drawn for HeyBelfy\./);
  assert.doesNotMatch(html, /pixelarticons/);
  for (const name of ['figtree', 'geistmono', 'pixelify']) assert.match(html, new RegExp(`href="licenses/OFL-${name}\.txt"`));
});

test('every picture the page asks for is in the site folder', () => {
  for (const [, src] of html.matchAll(/<img[^>]*\ssrc="([^"]+)"/g)) assert.ok(readFileSync(at(src)).length > 0, src);
});
