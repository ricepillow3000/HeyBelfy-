import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

test('she is a thing in a room: the hero has a pixel shelf under her bubble with a soft oval shadow on it, drawn from the logo colours, and no second seal', () => {
  const perch = html.match(/<div class="perch" aria-hidden="true">([\s\S]*?)<\/div>/)?.[1] ?? '';
  assert.match(perch, /<svg class="plank" viewBox="0 0 40 6" shape-rendering="crispEdges"/);
  assert.match(perch, /<i class="ground"><\/i>/);
  for (const [, hex] of perch.matchAll(/fill="#([0-9A-Fa-f]{6})"/g)) assert.ok(['141C33', '87A0FF', '4956D7', '23207A'].includes(hex.toUpperCase()), `#${hex} is a logo colour`);
  assert.ok(html.indexOf('class="perch"') > html.indexOf('class="win-logo"'), 'the shelf comes right after her bubble');
  assert.equal(declared('.ground')['border-radius'], '50%', 'a soft oval shadow');
  assert.equal(declared('.perch')['pointer-events'], 'none', 'the shelf never takes a tap');
  assert.equal((html.match(/viewBox="0 0 200 200"/g) || []).length, 1, 'still one Belfy');
});

test('on a phone the matterhorn and the time capsule flank Belfy in one row, never over a button', () => {
  assert.equal(declaredAt('.capsule', 23.4).display, 'contents');
  assert.equal(declaredAt('.mountain', 23.4).position, 'static');
  assert.equal(declaredAt('.capsule', 60).position, 'absolute', 'tablets keep the toys floating in the margins');
});

test('no browser default font sneaks in: every button takes the page font, so nothing is ever set in Arial', () => {
  assert.match(css, /(^|\n)button\{font-family:inherit\}/, 'buttons inherit Figtree instead of the system font');
  assert.doesNotMatch(css, /font-family:[^;}]*(Arial|Helvetica|Times)/i);
});

test('on a tablet the door card is a neat centred card, not a wide box with a dead middle, and captions are at least 14px', () => {
  assert.deepEqual([declaredAt('.tile-checkin', 60)['justify-self'], declaredAt('.tile-checkin', 60).width], ['center', 'min(100%,26rem)']);
  assert.deepEqual([declaredAt('.tile-checkin', 90)['justify-self'], declaredAt('.tile-checkin', 90).width], ['stretch', 'auto'], 'on a laptop it is one of three equal columns again');
  assert.equal(declared('.caption')['font-size'], '.875rem');
});
