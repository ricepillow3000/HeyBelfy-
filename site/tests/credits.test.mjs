import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { html } from './source.mjs';

const at = (p) => new URL(`../${p}`, import.meta.url);

test('John 2026-12-27, "yes u can download": the one font file ships with its whole licence, and its maker is in the credits', () => {
  const shipped = readdirSync(at(''), { recursive: true }).filter((f) => !/^(tests|node_modules)\b/.test(f) && /\.(woff2?|ttf|otf|eot)$/i.test(f));
  assert.deepEqual(shipped.map((f) => f.replaceAll('\\', '/')), ['fonts/w95fa.woff'], 'a font came back: put its licence file next to it and its maker in the credits');
  const licence = readFileSync(at('licenses/OFL-w95fa.txt'), 'utf8');
  for (const part of ['W95FA', 'Alina Sava', 'SIL OPEN FONT LICENSE Version 1.1', 'PERMISSION & CONDITIONS', 'TERMINATION', 'DISCLAIMER']) assert.ok(licence.includes(part), part);
  assert.match(html, /The font is <a href="https:\/\/fontsarena\.com\/w95fa-by-alina-sava\/"[^>]*>W95FA<\/a> by Alina Sava, <a href="licenses\/OFL-w95fa\.txt"[^>]*>SIL Open Font License<\/a>\./);
});

test('John 2026-12-23: the credits say the pixel art is hand drawn and name no stock icon set and no font that is gone', () => {
  assert.match(html, /pixel art: hand drawn for HeyBelfy\./);
  assert.doesNotMatch(html, /pixelarticons|pixelify|figtree|geist/i);
});

test('John 2026-12-27: the credits say the Windows name and flag are Microsoft\'s and we are not connected to them', () => {
  const credits = html.match(/<details class="licences[\s\S]*?<\/details>/)[0];
  assert.ok(credits.includes("The Windows name and flag belong to Microsoft. We're not connected to them."));
});

test('the Rive licence ships whole, with the copyright line MIT asks us to keep', () => {
  const licence = readFileSync(at('vendor/rive/LICENSE'), 'utf8').replace(/\r\n/g, '\n');
  assert.match(licence, /MIT License\n\nCopyright \(c\) 2020-2021 Rive\n\nPermission is hereby granted/);
  assert.match(licence, /The above copyright notice and this permission notice shall be included/);
});

test('every picture the page asks for is in the site folder', () => {
  for (const [, src] of html.matchAll(/<img[^>]*\ssrc="([^"]+)"/g)) assert.ok(readFileSync(at(src)).length > 0, src);
});
