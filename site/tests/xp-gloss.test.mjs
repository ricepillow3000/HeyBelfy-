import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared, declaredAt, gradientRules, strays } from './css.mjs';

test('John 2026-12-27, "make the bottom bar exactly like this": the bar is one flat white strip on every screen, with no shine, and start on it is flat too', () => {
  for (const rem of [23.4, 60, 90]) {
    assert.equal(declaredAt('.taskbar', rem).background, '#fff', `${rem}rem`);
    assert.equal(declaredAt('.start', rem).background, 'none', `${rem}rem`);
  }
});

test('the gradient fence stays tight: title bars and the pills on the small pages; John 2026-12-23: also her shadow on the carpet and the flat navy tint over the room photo in the ask; and the red line over the sound dish when sound is off, nothing else, and the bevels stay square', () => {
  const four = ['.belfy-px::after', '.speaker[aria-pressed=false]', '.stage::before', '.tile-ask .tile-body'];
  assert.deepEqual(strays().sort(), four.map((sel) => `${sel} background`));
  assert.deepEqual([...new Set(gradientRules().flatMap((g) => g.sels))].sort(), [...four, '.glossy', '.glossy.button-main', '.pill-shine', '.window-bar'].sort(), 'windows and the bar are flat now');
  assert.match(declared('.tile-ask .tile-body').background, /^linear-gradient\((rgb\([^)]*\)) 0 0\),/, 'the tint is one flat colour, not a fade');
  assert.equal(declared('.bevel')['border-radius'], '0', 'bevels are square');
  assert.equal(/gradient/.test(declared('.bevel').background ?? ''), false, 'ordinary bevel buttons stay flat');
});
