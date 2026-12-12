import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared } from './css.mjs';
import { resolve, ratio, lum } from './colour.mjs';
import { GLASS, strays } from './css.mjs';

const split = (value) => value.match(/^linear-gradient\((color-mix\(in srgb,var\(--\w+\) \d+%,var\(--\w+\)\)|var\(--\w+\)) 50%,(color-mix\(in srgb,var\(--\w+\) \d+%,var\(--\w+\)\)|var\(--\w+\)) 50%\)$/);
const PLACES = ['.window-bar', '.taskbar', '.start'];

test('the XP gloss is a glassy top: title bars, the taskbar and the start button are a lighter top half over a deeper bottom half with a sharp line between, in logo colours only', () => {
  for (const sel of PLACES) {
    const parts = split(declared(sel).background ?? '');
    assert.ok(parts, `${sel} has a two tone glass gradient`);
    const [top, bottom] = [resolve(parts[1]), resolve(parts[2])];
    assert.ok(lum(top) > lum(bottom), `${sel}: the top half is the lighter one`);
    assert.ok(ratio(top, bottom) < 2.5, `${sel}: the two halves stay gentle`);
  }
});

test('words on the glass hold 4.5 to 1 on both halves: white on the title bars and the taskbar, ink on the start button', () => {
  for (const [sel, text] of [['.window-bar', 'var(--white)'], ['.taskbar', 'var(--white)'], ['.start', 'var(--ink)']]) {
    const parts = split(declared(sel).background);
    for (const face of [parts[1], parts[2]]) assert.ok(ratio(resolve(text), resolve(face)) >= 4.5, `${sel}: ${text} on ${face}`);
  }
});

test('the gradient fence stays tight: windows, title bars, the taskbar, the bubble rim and the start button, nothing else, and the buttons stay square', () => {
  assert.deepEqual(GLASS, ['.window', '.window-bar', '.taskbar', '.start']);
  assert.deepEqual(strays(), []);
  for (const sel of ['.start', '.bevel']) assert.equal(declared(sel)['border-radius'] ?? '0', '0', `${sel} is square`);
  assert.equal(/gradient/.test(declared('.bevel').background ?? ''), false, 'ordinary bevel buttons stay flat');
});
