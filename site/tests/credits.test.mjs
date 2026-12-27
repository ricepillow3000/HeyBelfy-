import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { css, html } from './source.mjs';

const at = (p) => new URL(`../${p}`, import.meta.url);

test('John 2026-12-27, the plain Arial everyone already has: the site ships no font file at all, so there is no font licence it could be missing', () => {
  const shipped = readdirSync(at(''), { recursive: true }).filter((f) => !/^(tests|node_modules)\b/.test(f) && /\.(woff2?|ttf|otf|eot)$/i.test(f));
  assert.deepEqual(shipped, [], 'a font came back: put its licence file next to it and its maker in the credits');
  assert.doesNotMatch(css, /@font-face/);
});

test('John 2026-12-23: the credits say the pixel art is hand drawn and name no stock icon set and no font that is gone', () => {
  assert.match(html, /pixel art: hand drawn for HeyBelfy\./);
  assert.doesNotMatch(html, /pixelarticons|pixelify|figtree|geist|OFL-|open font licen/i);
});

test('every picture the page asks for is in the site folder', () => {
  for (const [, src] of html.matchAll(/<img[^>]*\ssrc="([^"]+)"/g)) assert.ok(readFileSync(at(src)).length > 0, src);
});
