import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

test('John, 2026-12-12: "remove the table thing under the logo, makes no sense." The hero has no shelf, plank or ground shadow under Belfy, and still one Belfy', () => {
  assert.doesNotMatch(html, /class="perch"|class="plank"|class="ground"/);
  assert.doesNotMatch(css, /\.(perch|plank|ground)\b/);
  assert.equal((html.match(/viewBox="0 0 200 200"/g) || []).length, 1, 'still one Belfy');
});

test('John 2026-12-23: on a phone the time machine sits beside Belfy in the room row, never over a button, and the matterhorn moved to the stickers', () => {
  const row = (sel, rem) => declaredAt(sel, rem)['grid-area'].split('/')[0].trim();
  assert.equal(declaredAt('.capsule', 23.4).display, 'contents');
  assert.equal(declaredAt('.time-machine', 23.4).position, 'relative', 'it takes its own cell instead of floating');
  assert.deepEqual([declaredAt('.time-machine', 23.4)['grid-area'], declaredAt('.stage', 23.4)['grid-area']], ['3 / 1', '3 / 2'], 'left of Belfy, same row');
  assert.equal(declaredAt('.hero-copy .waitlist', 23.4)['grid-row'], '5', 'the form and its buttons are further down');
  assert.equal(declaredAt('.capsule', 60).position, 'relative');
  assert.equal(row('.capsule', 60), row('.stage', 60), 'on a tablet it floats in the margin of the same row');
});

test('no browser default font sneaks in: every button takes the page font, so nothing is ever set in Arial', () => {
  assert.match(css, /(^|\n)button\{font-family:inherit\}/, 'buttons inherit Figtree instead of the system font');
  assert.doesNotMatch(css, /font-family:[^;}]*(Arial|Helvetica|Times)/i);
});

test('John 2026-12-23: on a tablet the hallway is a neat single card beside the desk, not a wide box with a dead middle, and captions are at least 14px', () => {
  assert.deepEqual(['.tile-study', '.tile-checkin'].map((sel) => declaredAt(sel, 60)['grid-column'] ?? 'auto'), ['auto', 'auto'], 'one column each');
  assert.match(html, /class="tile tile-study reveal"[\s\S]*?<\/article>\s*<article class="tile tile-checkin /, 'the hallway comes right after the desk');
  assert.equal(declared('.caption')['font-size'], '.875rem');
});
