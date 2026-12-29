import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared, declaredAt, gradientRules, strays } from './css.mjs';
import { flat } from './colour.mjs';

test('John 2026-12-27, "make the bottom bar exactly like this": the bar is one flat white strip on every screen, with no shine, and start on it is flat too', () => {
  for (const rem of [23.4, 60, 90]) {
    assert.equal(flat(declaredAt('.taskbar', rem).background), '#FFFFFF', `${rem}rem`);
    assert.equal(declaredAt('.start', rem).background, 'none', `${rem}rem`);
  }
});

test('the gradient fence stays tight: title bars; John 2026-12-23: also her shadow on the carpet and the flat navy tint over the room photo in the ask; and John 2026-12-27: the red line over the sound dish when sound is off and the solid cutout of the notepad grid, nothing else, and the bevels stay square', () => {
  const four = ['.belfy-px::after', '.speaker[aria-pressed=false]', '.stage::before', '.tile-ask .tile-body'];
  const grid = ['.tile-body::after', '.letter::after', '.legal .window-body::after', '.gallery .note-pages::after', '.welcome-page::after'];
  assert.deepEqual(strays().sort(), [...four.map((sel) => `${sel} background`), `${grid.join()} mask`].sort());
  assert.deepEqual([...new Set(gradientRules().flatMap((g) => g.sels))].sort(), [...four, ...grid, '.window-bar'].sort(), 'windows and the bar are flat now');
  assert.match(declared('.tile-ask .tile-body').background, /^linear-gradient\((rgb\([^)]*\)) 0 0\),/, 'the tint is one flat colour, not a fade');
  assert.equal(declared('.bevel')['border-radius'], '0', 'bevels are square');
  assert.equal(/gradient/.test(declared('.bevel').background ?? ''), false, 'ordinary bevel buttons stay flat');
});
