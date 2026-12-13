import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

test('John, 2026-12-12: "remove the table thing under the logo, makes no sense." The hero has no shelf, plank or ground shadow under Belfy, and still one Belfy', () => {
  assert.doesNotMatch(html, /class="perch"|class="plank"|class="ground"/);
  assert.doesNotMatch(css, /\.(perch|plank|ground)\b/);
  assert.equal((html.match(/viewBox="0 0 200 200"/g) || []).length, 1, 'still one Belfy');
});

test('on a phone the matterhorn and the time capsule flank Belfy in one row, never over a button', () => {
  assert.equal(declaredAt('.capsule', 23.4).display, 'contents');
  assert.equal(declaredAt('.mountain', 23.4).position, 'static');
  assert.equal(declaredAt('.capsule', 60).position, 'relative', 'tablets set the toys in the globe row, floating in its margins');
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
