import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared } from './css.mjs';
import { offDesk } from './source.mjs';
import { resolve, ratio, lum } from './colour.mjs';
import { GLASS, strays } from './css.mjs';

const split = (value) => value.match(/^linear-gradient\((color-mix\(in srgb,var\(--\w+\) \d+%,var\(--\w+\)\)|var\(--\w+\)) 50%,(color-mix\(in srgb,var\(--\w+\) \d+%,var\(--\w+\)\)|var\(--\w+\)) 50%\)$/);
const PLACES = ['.taskbar'];

test('the XP gloss is a glassy top: the taskbar (title bars are the Win98 fade since John 2026-12-22) is a lighter top half over a deeper bottom half with a sharp line between, in logo colours only', () => {
  for (const sel of PLACES) {
    const parts = split(declared(sel, offDesk).background ?? '');
    assert.ok(parts, `${sel} has a two tone glass gradient on a phone and a tablet. John 2026-12-22, "mimic the menu bar bottom left": the laptop desk gets a flat icy Win98 bar instead`);
    const [top, bottom] = [resolve(parts[1]), resolve(parts[2])];
    assert.ok(lum(top) > lum(bottom), `${sel}: the top half is the lighter one`);
    assert.ok(ratio(top, bottom) < 2.5, `${sel}: the two halves stay gentle`);
  }
});

test('words on the glass hold 4.5 to 1 on both halves: white on the taskbar', () => {
  for (const [sel, text] of [['.taskbar', 'var(--white)']]) {
    const parts = split(declared(sel, offDesk).background);
    for (const face of [parts[1], parts[2]]) assert.ok(ratio(resolve(text), resolve(face)) >= 4.5, `${sel}: ${text} on ${face}`);
  }
});

test('the gradient fence stays tight: windows, title bars, the taskbar, the bubble rim and the pills, nothing else, and the bevels stay square', () => {
  assert.deepEqual(GLASS, ['.window', '.window-bar', '.inactive>.window-bar', '.taskbar'], 'John 2026-12-22: the faded title bar of a window you are not in is still a title bar');
  assert.deepEqual(strays(), []);
  assert.equal(declared('.bevel')['border-radius'], '0', 'bevels are square');
  assert.equal(/gradient/.test(declared('.bevel').background ?? ''), false, 'ordinary bevel buttons stay flat');
});
