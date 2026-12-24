import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared, declaredAt } from './css.mjs';

test('on a tablet the time machine stands in the right margin level with the globe, nothing below the hero', () => {
  for (const rem of [48, 60]) {
    assert.equal(declaredAt('.capsule', rem)['--my'], 'calc(50% - 2.5rem)', `${rem}rem: the middle of the 5rem button sits at 50 percent of Belfy's row, where the globe is`);
    assert.equal(declaredAt('.time-machine', rem).right, 'var(--mx)');
    assert.equal(declaredAt('.time-machine', rem).top, 'var(--my)');
    assert.equal(declaredAt('.hero', rem)['padding-top'], 'var(--s4)', `${rem}rem: no band above the headline, the time machine is beside the globe`);
  }
});

test('John 2026-12-23: on a phone the time machine sits at the left of Belfy, 44px or more to tap, never over a button', () => {
  for (const rem of [20, 23.4, 30, 47.9]) {
    const machine = declaredAt('.time-machine', rem);
    assert.equal(declaredAt('.capsule', rem).display, 'contents', `${rem}rem: the time machine joins Belfy's row`);
    assert.equal(machine.display, 'grid', `${rem}rem: the time machine is a button on a phone`);
    assert.equal(machine.position, 'relative', 'in the row, not lifted out');
    assert.deepEqual([machine['min-width'], machine['min-height']], ['2.75rem', '2.75rem']);
    assert.equal(machine['grid-area'], '3 / 1');
    assert.equal(declaredAt('.stage', rem)['grid-area'], '3 / 2');
  }
});

test('HB-337: the time capsule writes under the small print instead of floating beside the time machine', () => {
  const line = declared('.capsule-line');
  assert.equal(line['font-size'], '.875rem', 'the line matches the privacy note');
  assert.equal(declared('.capsule-line:empty').height, '0', 'and takes no room until it has words');
});
