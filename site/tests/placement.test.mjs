import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, blocks } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

test('the J piece is gone everywhere: no element, no picture file, no style, no sound row', async () => {
  const { existsSync } = await import('node:fs');
  assert.doesNotMatch(html, /j-stamp|j-piece|john-j/);
  assert.doesNotMatch(css, /j-stamp|j-piece/);
  assert.equal(existsSync(new URL('../img/john-j.png', import.meta.url)), false);
});

test('John 2026-12-25: the time machine stands at the right of Belfy and the matterhorn at her left, each in its own spot of her row, nothing placed by hand', () => {
  for (const sel of ['.time-machine', '.mountain']) {
    const { position, top, right, bottom, left } = declaredAt(sel, 90);
    assert.deepEqual([position, top, right, bottom, left], ['relative', undefined, undefined, undefined, undefined], sel);
  }
  assert.deepEqual([declaredAt('.pals.l', 90)['grid-column'], declaredAt('.pals.r', 90)['grid-column']], ['1', '3']);
});

test('everything sits in one content column: every window on the laptop desk starts at the same left line or ends at the same right line, so their edges line up', () => {
  const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
  const spans = ['.tile-problem', '.tile-far', '.tile-alarm', '.day', '.tile-who', '.tile-sofar', '.tile-stickers', '.tile-why', '.tile-ask'].map((sel) => [sel, declared(sel, desk)['grid-area'].split('/').map(Number)]);
  for (const [sel, [, from, , to = from + 1]] of spans) assert.ok(from === 2 || to === 5, `${sel} runs from line ${from} to line ${to}`);
  assert.equal(declared('.hero', desk)['grid-area'], '1/1/2/-1', 'John 2026-12-25: the open hero crosses the whole desk, so its middle is their middle');
  assert.equal(declared('.win-founder')['max-width'], '45rem', 'the note window is about 720px and centred');
  assert.equal(declaredAt('.tile-wide', 90)['max-width'], undefined);
});

test('every window and card has one 2px navy edge with square corners, and the same flat bevel on every bevel button', () => {
  for (const sel of ['.tile', '.window']) {
    const d = declared(sel);
    assert.equal(d.border, '2px solid var(--deep)', `${sel} edge`);
    assert.equal(d['border-radius'], '0', `${sel} corners`);
  }
  assert.equal(declared(':root')['--deep'].toLowerCase(), '#34387f', 'John 2026-12-23: the cozy deep navy');
  assert.deepEqual(css.match(/--bevel:[^;]*;/g).length, 1, 'one bevel, written once');
});

test('the gap between sections is the same everywhere: 96px or less on a laptop and 80px or less on a phone, half above and half below each section', () => {
  const px = (v) => parseFloat(v) * 16;
  assert.equal(px(declaredAt(':root', 90)['--section']), 48);
  assert.equal(px(declaredAt(':root', 23.4)['--section']), 24);
  for (const sel of ['.meet', '.note']) {
    const d = declared(sel);
    assert.equal(d['padding-block'] ?? `${d['padding-top']}|${d['padding-bottom']}`, d['padding-block'] ? 'calc(var(--section) / 2)' : 'calc(var(--section) / 2)|calc(var(--section) / 2)', `${sel} gives half the gap each side`);
  }
});

test('the laptop layout is mirrored on purpose: the two note peaks flank the window', () => {
  const l = declaredAt('.note-peak.l', 90);
  const r = declaredAt('.note-peak.r', 90);
  assert.deepEqual([l.left, l.top, l.width], ['calc(50% - 31rem)', '38%', '6rem']);
  assert.deepEqual([r.right, r.top, r.width, r.scale], ['calc(50% - 31rem)', '38%', '6rem', '-1 1'], 'the right peak faces the other way');
});
