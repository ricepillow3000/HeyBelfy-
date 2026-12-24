import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared, declaredAt } from './css.mjs';
import { GLASS, strays } from './css.mjs';

test('John 2026-12-23: the bar at the bottom is one flat cream Win98 bar on every screen, the shiny blue glass is gone, and only its buttons are glossy on a phone', () => {
  for (const rem of [23.4, 60, 90]) assert.equal(declaredAt('.taskbar', rem).background, 'var(--icy)', `${rem}rem`);
  assert.match(declaredAt('.glossy', 23.4).background, /^linear-gradient/);
});

test('the gradient fence stays tight: windows, title bars and the pills; John 2026-12-23: also the ceiling light on her bubble, her shadow on the carpet and the flat navy tint over the room photo in the ask, nothing else, and the bevels stay square', () => {
  assert.deepEqual(GLASS, ['.window', '.window-bar', '.inactive>.window-bar', '.taskbar'], 'John 2026-12-22: the faded title bar of a window you are not in is still a title bar');
  assert.deepEqual(strays().sort(), ['.belfy-px::after background', '.gloss::before,.gloss::after background', '.stage::before background', '.tile-ask .tile-body background']);
  assert.match(declared('.tile-ask .tile-body').background, /^linear-gradient\((rgb\([^)]*\)) 0 0\),/, 'the tint is one flat colour, not a fade');
  assert.equal(declared('.bevel')['border-radius'], '0', 'bevels are square');
  assert.equal(/gradient/.test(declared('.bevel').background ?? ''), false, 'ordinary bevel buttons stay flat');
});
