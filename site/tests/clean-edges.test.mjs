import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared } from './css.mjs';

test('the sound bubbles leave room below them, so the ring button never touches them', () => {
  assert.equal(declared('.noise').margin, 'var(--s2) var(--s3) var(--s4)', 'a 16px margin under each bubble, 12px or more of clear space to the button');
});
