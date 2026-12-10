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

test('the page has five svg.px-seal seals for the swap to find', () => {
  assert.equal([...html.matchAll(/<svg class="px-seal"/g)].length, 5);
});

test('the svg and css waves stay as the fallback: hidden only once the canvas is there', () => {
  assert.match(css, /svg\.px-seal\.rive-on\{display:none\}/);
  assert.match(css, /canvas\.px-seal\[hidden\]\{display:none\}/, 'a seal canvas that has not loaded takes no room');
  assert.match(css, /\.ocean\.rive-on>svg\{display:none\}/);
});

test('the seal canvas has one pixel of headroom: 40 by 36 with a margin-top of -4px', () => {
  const seal = css.match(/canvas\.px-seal\{([^}]*)\}/)?.[1] ?? '';
  assert.match(seal, /width:40px/);
  assert.match(seal, /height:36px/);
  assert.match(seal, /margin-top:-4px/);
  assert.match(seal, /animation:none/, 'a canvas made after the page opens must not replay the desk fade-up and vanish for half a second');
});

test('the ocean canvas fills the 15rem by 7rem water from its right edge, so the sun keeps its spot', () => {
  const water = css.match(/\.ocean>canvas\{([^}]*)\}/)?.[1] ?? '';
  for (const rule of ['position:absolute', 'right:0', 'top:0', 'width:15rem', 'height:7rem']) assert.ok(water.includes(rule), `.ocean>canvas needs ${rule}`);
});
