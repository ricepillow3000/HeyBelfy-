import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, statSync } from 'node:fs';

const at = (p) => new URL(p, import.meta.url);
const css = readFileSync(at('../style.css'), 'utf8');
const html = readFileSync(at('../index.html'), 'utf8');

test('the sea Rive file is the local export: under 6000 bytes, so no font or splash slips in', () => {
  assert.ok(existsSync(at('../rive/sea.riv')), 'build rive/sea with the local rive --publish and copy rive/sea/build/sea.riv to site/rive/sea.riv');
  assert.ok(statSync(at('../rive/sea.riv')).size < 6000, 'the file is too big: a font or the splash got packed in');
});

test('sea.riv is built from rive/sea itself, with no font packed in', () => {
  const scene = readFileSync(at('../../rive/sea/scene.rml'), 'utf8');
  assert.doesNotMatch(scene, /<FontAsset/, 'the seals and the ocean draw no text, so no font');
});

test('HB-337: the page has one svg.px-seal seal for the swap to find', () => {
  assert.equal([...html.matchAll(/<svg class="px-seal"/g)].length, 1);
});

test('the svg and css waves stay as the fallback: hidden only once the canvas is there', () => {
  assert.match(css, /svg\.px-seal\.rive-on\{display:none\}/);
  assert.match(css, /canvas\.px-seal\[hidden\]\{display:none\}/, 'a seal canvas that has not loaded takes no room');
});

test('John 2026-12-23: the seal stands in the toy row under the stickers: 40 by 36, so 4px of headroom stays above the art, in a box at least 44px to tap', () => {
  const seal = css.match(/canvas\.px-seal\{([^}]*)\}/)?.[1] ?? '';
  assert.match(seal, /width:40px/);
  assert.match(seal, /height:36px/);
  assert.match(css, /\.toys>\*\{[^}]*min-width:2\.75rem;min-height:2\.75rem/, 'every toy in the row is easy to tap');
  assert.match(html.match(/<div class="toys">[\s\S]*?<\/div>/)[0], /<svg class="px-seal"/);
  assert.doesNotMatch(seal, /animation/, 'a tap hop has to be able to run on the canvas');
});

