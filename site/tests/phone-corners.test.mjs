import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared, declaredAt } from './css.mjs';

test('John 2026-12-25: on a tablet the time machine stands in Belfy\'s own row, level with the middle of the globe, nothing below the hero', () => {
  for (const rem of [48, 60]) {
    assert.equal(declaredAt('.pals', rem)['grid-row'], '3', `${rem}rem`);
    assert.equal(declaredAt('.pals', rem)['align-items'], 'center');
    assert.equal(declaredAt('.pals :is(.mountain,.time-machine)', rem)['grid-area'], '1/2/3');
    assert.equal(declaredAt('.hero', rem)['padding-block'], 'var(--s4) var(--s5)', `${rem}rem: no band above the headline`);
  }
});

test('John 2026-12-25: on a phone the time machine sits at the right of Belfy, 44px or more to tap, never over a button', () => {
  for (const rem of [20, 23.4, 30, 47.9]) {
    const machine = declaredAt('.time-machine', rem);
    assert.deepEqual([declaredAt('.pals', rem)['grid-row'], declaredAt('.pals.r', rem)['grid-column']], ['3', '3'], `${rem}rem: the time machine joins Belfy's row`);
    assert.equal(machine.display, 'grid', `${rem}rem: the time machine is a button on a phone`);
    assert.equal(machine.position, 'relative', 'in the row, not lifted out');
    assert.deepEqual([machine['min-width'], machine['min-height']], ['2.75rem', '2.75rem']);
    assert.equal(declaredAt('.stage', rem)['grid-area'], '3/2');
  }
});

test('HB-337: the time capsule writes under the small print instead of floating beside the time machine', () => {
  const line = declared('.capsule-line');
  assert.equal(line['font-size'], '.875rem', 'the line matches the privacy note');
  assert.equal(declared('.capsule-line:empty').height, '0', 'and takes no room until it has words');
});
