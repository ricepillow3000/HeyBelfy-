import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared } from './css.mjs';

test('HB-337: the time capsule writes under the small print instead of floating beside the time machine', () => {
  const line = declared('.capsule-line');
  assert.equal(line['font-size'], '.875rem', 'the line matches the privacy note');
  assert.equal(declared('.capsule-line:empty').height, '0', 'and takes no room until it has words');
});
