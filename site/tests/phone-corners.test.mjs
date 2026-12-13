import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

test('on a tablet the two props stand in the side margins level with the globe: the matterhorn at the left, the Nokia at the right, nothing below the hero', () => {
  for (const rem of [48, 60]) {
    assert.equal(declaredAt('.capsule', rem)['--my'], 'calc(50% - 2.75rem)', `${rem}rem: the middle of the 5.5rem tile sits at 50 percent of Belfy's row, where the globe is`);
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
    assert.equal(declaredAt('.nokia', rem).position, 'static');
    assert.equal(declaredAt('.mountain', rem).position, 'static', `${rem}rem: the matterhorn is in the row, so no toy can ever sit over a button`);
    assert.equal(declaredAt('.mountain', rem)['grid-area'], '3 / 1');
    assert.equal(declaredAt('.nokia', rem)['grid-area'], '3 / 3');
  }
});

test('the time capsule note stays on one line beside the Nokia and does not shrink the mono text to fit', () => {
  const note = declaredAt('.nokia-note', 48);
  assert.deepEqual([note.width, note['white-space']], ['max-content', 'nowrap']);
  assert.equal(note.padding, '.3rem .35rem');
  assert.equal(declared('.nokia-note')['font-size'], '1rem', 'the mono is the allowed 16px');
  assert.equal(declaredAt('.nokia-note', 48).right, 'calc(var(--mx) + 3.5rem)', 'it sits beside the Nokia, not under it');
});

test('the word sticker takes the place of the note on a tablet while it is open, so the two never overlap', () => {
  assert.match(css, /@media \(max-width:79\.99rem\)\{\s*\.capsule:has\(\.word-note:not\(\[hidden\]\)\) \.nokia-note\{display:none\}/);
});

test('the sticker is 144px at most', () => {
  assert.equal(declaredAt('.word-note', 48).width, '9rem');
});
