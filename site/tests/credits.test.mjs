import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html } from './source.mjs';

const at = (p) => new URL(`../${p}`, import.meta.url);

test('John 2026-12-23: the pixel font is gone, and each font still here has its licence file next to it', () => {
  for (const name of ['figtree', 'geistmono', 'inter']) assert.match(readFileSync(at(`licenses/OFL-${name}.txt`), 'utf8'), /SIL OPEN FONT LICENSE Version 1\.1/);
});

test('John 2026-12-23: the credits say the pixel art is hand drawn and thank the maker of each font still here, with no stock icon set and no gone font left to credit', () => {
  assert.match(html, /pixel art: hand drawn for HeyBelfy\./);
  assert.doesNotMatch(html, /pixelarticons|pixelify/i);
  for (const name of ['figtree', 'geistmono', 'inter']) assert.match(html, new RegExp(`href="licenses/OFL-${name}\.txt"`));
});

test('every picture the page asks for is in the site folder', () => {
  for (const [, src] of html.matchAll(/<img[^>]*\ssrc="([^"]+)"/g)) assert.ok(readFileSync(at(src)).length > 0, src);
});
