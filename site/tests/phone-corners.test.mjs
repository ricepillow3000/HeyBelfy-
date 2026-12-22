import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared, declaredAt } from './css.mjs';

test('on a tablet the two props stand in the side margins level with the globe: the matterhorn at the left, the Nokia at the right, nothing below the hero', () => {
  for (const rem of [48, 60]) {
    assert.equal(declaredAt('.capsule', rem)['--my'], 'calc(50% - 2.5rem)', `${rem}rem: the middle of the 5rem button sits at 50 percent of Belfy's row, where the globe is`);
    assert.equal(declaredAt('.mountain', rem).left, 'var(--mx)');
    assert.equal(declaredAt('.nokia', rem).right, 'var(--mx)');
    assert.equal(declaredAt('.nokia', rem).top, 'var(--my)');
    assert.equal(declaredAt('.hero', rem)['padding-top'], 'var(--s4)', `${rem}rem: no band above the headline, the props are beside the globe`);
  }
});

test('on a phone the matterhorn and the time capsule sit either side of Belfy, mirrored, each 44px or more to tap, never over a button', () => {
  for (const rem of [20, 23.4, 30, 47.9]) {
    assert.equal(declaredAt('.capsule', rem).display, 'contents', `${rem}rem: the matterhorn and the capsule join Belfy's row`);
    assert.equal(declaredAt('.nokia', rem).display, 'grid', `${rem}rem: the Nokia is a button on a phone`);
    assert.equal(declaredAt('.nokia', rem).position, 'relative', 'in the row, not lifted out: relative only so the hint label can sit on it');
    assert.equal(declaredAt('.mountain', rem).position, 'static', `${rem}rem: the matterhorn is in the row, so no toy can ever sit over a button`);
    assert.equal(declaredAt('.mountain', rem)['grid-area'], '3 / 1');
    assert.equal(declaredAt('.nokia', rem)['grid-area'], '3 / 3');
  }
});

test('HB-337: the time capsule writes under the small print instead of floating beside the Nokia', () => {
  assert.equal(declaredAt('.nokia-note', 48).width, undefined, 'the floating bubble is gone');
  const line = declared('.capsule-line');
  assert.equal(line['font-size'], '.875rem', 'the line matches the privacy note');
  assert.equal(declared('.capsule-line:empty').height, '0', 'and takes no room until it has words');
});
