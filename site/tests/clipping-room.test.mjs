import { test } from 'node:test';
import assert from 'node:assert/strict';
import { outsideMedia } from './source.mjs';
import { declaredAt } from './css.mjs';

test('the note window is as wide as the cards, the whole content column, and a readable 720px window, centred', () => {
  for (const rem of [23.4, 48, 90]) assert.equal(declaredAt('.win-founder', rem).margin, '0 auto', `${rem}rem`);
  assert.equal(declaredAt('.win-founder', 90)['max-width'], '45rem', 'the window is about 720px, so the letter fills it with no empty sides');
});

test('on a phone the start button, and the home button on the small pages, keep their own size, never stretched wide, and the tray keeps to the right', () => {
  for (const sel of ['.taskbar>.start', '.taskbar>.join-now']) {
    assert.equal(declaredAt(sel, 23.4)['flex'], '0 0 auto', `${sel} does not grow`);
    assert.equal(declaredAt(sel, 23.4)['min-width'], undefined, `${sel} is as wide as its words, never stretched`);
  }
  assert.match(outsideMedia, /\.tray\{[^}]*margin-left:auto/, 'the tray keeps to the right');
});
