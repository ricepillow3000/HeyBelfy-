import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html } from './source.mjs';
import { declared } from './css.mjs';
import { logo } from './colour.mjs';

const dataUris = [...css.matchAll(/url\("data:image\/svg\+xml,([^"]*)"\)/g)].map((m) => decodeURIComponent(m[1])).filter((u) => /viewBox='0 0 28 28'/.test(u));

test('the ice sections are calm: no pale pixel blobs beside the heading or the note, no texture picture at all, only the cards and the window on a flat icy colour', () => {
  assert.equal(dataUris.length, 0, 'no glow picture');
  assert.doesNotMatch(css, /\.(meet|note)::after/, 'the smudges are gone');
  assert.equal(declared('.meet').isolation, 'isolate');
  assert.doesNotMatch(css, /repeat-y/, 'no strips repeating down the margins');
});

test('the gaps between sections are closed: the cards run to the note with one small step, and the note window is as wide as the cards', () => {
  assert.equal(declared('.meet')['padding-bottom'], 'calc(var(--section) / 2)');
  assert.equal(declared('.note')['padding-top'], 'calc(var(--section) / 2)', 'the same half gap as every section');
  const founder = declared('.win-founder');
  assert.equal(founder['max-width'], '45rem', 'the window is a 720px column');
  assert.equal(founder.margin, '0 auto');
});

test('a pixel envelope waits in the join band, a handmade prop', () => {
  const join = html.match(/<section class="join"[\s\S]*?<\/section>/)[0];
  const prop = join.match(/<svg class="prop join-prop"[\s\S]*?<\/svg>/)?.[0] ?? '';
  assert.ok((prop.match(/<rect/g) || []).length >= 20, 'a pixel envelope');
  for (const [, hex] of prop.matchAll(/fill="#([0-9A-Fa-f]{6})"/g)) assert.ok(hex.toLowerCase() in logo);
  assert.ok(join.indexOf('class="prop') < join.indexOf('<h2'), 'it sits above the heading, never over the words');
  assert.match(declared('.prop')['image-rendering'], /pixelated/);
});

test('the join prop has no orphan: no white bar floats above it, every square sits inside its drawn frame', () => {
  const prop = html.match(/<svg class="prop join-prop"[\s\S]*?<\/svg>/)[0];
  const [, top] = prop.match(/viewBox="0 (\d+) 15 \d+"/);
  const ys = [...prop.matchAll(/<rect x="\d+" y="(\d+)"/g)].map((m) => Number(m[1]));
  assert.equal(Math.min(...ys), Number(top), 'the first square is on the first row of the frame, so nothing is cut off or left floating');
});
