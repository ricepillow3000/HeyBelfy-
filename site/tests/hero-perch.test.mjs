import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

test('John, 2026-12-12: "remove the table thing under the logo, makes no sense." The hero has no shelf, plank or ground shadow under Belfy, and still one Belfy', () => {
  assert.doesNotMatch(html, /class="perch"|class="plank"|class="ground"/);
  assert.doesNotMatch(css, /\.(perch|plank|ground)\b/);
  assert.equal((html.match(/viewBox="0 0 200 200"/g) || []).length, 1, 'still one Belfy');
});

test('John 2026-12-25: on every screen the matterhorn sits left of Belfy and the time machine right of her, in her own row, never over a button', () => {
  assert.match(html, /<div class="pals l">[\s\S]*?class="mountain"[\s\S]*?<div class="pals r">[\s\S]*?class="time-machine"/);
  for (const rem of [23.4, 60, 90]) {
    assert.equal(declaredAt('.pals', rem)['grid-row'], '3', `${rem}rem`);
    assert.equal(declaredAt('.stage', rem)['grid-area'], '3/2');
    assert.equal(declaredAt('.time-machine', rem).position, 'relative', 'it takes its own cell instead of floating');
    assert.equal(declaredAt('.hero-copy .waitlist', rem)['grid-area'], '4/1/5/-1', 'the form and its buttons are further down');
  }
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
