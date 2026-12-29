import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, outsideMedia, blocks } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

test('the note window is as wide as the cards, the whole content column, and a readable 720px window, centred', () => {
  for (const rem of [23.4, 48, 90]) assert.equal(declaredAt('.win-founder', rem).margin, '0 auto', `${rem}rem`);
  assert.equal(declaredAt('.win-founder', 90)['max-width'], '45rem', 'the window is about 720px, so the letter fills it with no empty sides');
});

test('the start button, the home button on the small pages and the four little icons keep their own size at every width, never stretched or squeezed, and the tray keeps to the right', () => {
  const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
  for (const sel of ['.start', '.quick']) {
    for (const rem of [20, 23.4, 48, 90]) {
      const b = declaredAt(sel, rem);
      assert.equal(b.flex, 'none', `${sel} neither grows nor shrinks at ${rem}rem`);
      assert.equal(b['min-width'], '2.75rem', `${sel} keeps room for a thumb at ${rem}rem`);
      assert.equal(b.width, undefined, `${sel} is as wide as what is in it`);
    }
    for (const k of ['flex', 'width']) assert.equal(declared(sel, desk)[k], undefined, `${sel} on the laptop desk`);
  }
  assert.match(outsideMedia, /\.tray\{[^}]*margin-left:auto/, 'the tray keeps to the right');
  assert.equal(declaredAt('.taskbar', 23.4).display, 'flex');
});
