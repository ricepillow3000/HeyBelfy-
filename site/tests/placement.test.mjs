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

test('John 2026-12-23: the toy phone is a time machine now, and it stands at the right of Belfy level with the bottom of her bubble, 5rem big, while the matterhorn is a stamp in the stickers', () => {
  const machine = declaredAt('.time-machine', 90);
  assert.deepEqual([machine.position, machine.top, machine.right], ['absolute', 'var(--my)', 'var(--mx)']);
  assert.deepEqual([machine.width, machine.height], ['5rem', '5rem']);
  assert.equal(declaredAt('.capsule', 90)['--my'], 'calc(var(--belfy) - 5rem)');
  assert.equal(declaredAt('.capsule', 90)['--mx'], 'calc(50% - var(--belfy) / 2 - 7.5rem)', 'it hugs Belfy');
  assert.deepEqual([declaredAt('.mountain', 90).left, declaredAt('.mountain', 90).top], [undefined, undefined], 'the matterhorn sits in its stamp, not in the hero');
});

test('everything sits in one content column: every window on the laptop desk starts at the same left line or ends at the same right line, so their edges line up', () => {
  const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
  const spans = ['.tile-problem', '.tile-far', '.tile-alarm', '.day', '.tile-who', '.tile-sofar', '.tile-stickers', '.tile-why', '.tile-ask'].map((sel) => [sel, declared(sel, desk)['grid-area'].split('/').map(Number)]);
  for (const [sel, [, from, , to = from + 1]] of spans) assert.ok(from === 2 || to === 5, `${sel} runs from line ${from} to line ${to}`);
  assert.equal(declared('.welcome', desk)['grid-column'], '2/5', 'the welcome window fills the same column');
  assert.equal(declared('.win-founder')['max-width'], '45rem', 'the note window is about 720px and centred');
  assert.equal(declaredAt('.tile-wide', 90)['max-width'], undefined);
});

test('John 2026-12-27: every window and card has the one raised gray edge, 2px deep, with square corners and no navy line', () => {
  for (const sel of ['.tile', '.window']) {
    const d = declared(sel);
    assert.equal(d['box-shadow'], 'var(--bevel)', `${sel} edge`);
    assert.equal(d.border, undefined, `${sel} has no second edge`);
    assert.equal(d['border-radius'], '0', `${sel} corners`);
  }
  const deepest = declared(':root')['--bevel'].split(',').map((s) => Math.abs(parseFloat(s.trim().split(' ')[1])));
  assert.deepEqual([deepest.length, Math.max(...deepest)], [4, 2], 'two lines on each side, 2px in all');
  assert.equal(declared('.window').padding, '4px', 'the page inside never covers the edge');
  assert.equal(declared('.tile').padding, '4px');
  assert.equal(css.match(/--bevel:[^;]*;/g).length, 2, 'one bevel, written once for light and once for dark');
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
