import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

test('the J piece is gone everywhere: no element, no picture file, no style, no sound row', async () => {
  const { existsSync } = await import('node:fs');
  assert.doesNotMatch(html, /j-stamp|j-piece|john-j/);
  assert.doesNotMatch(css, /j-stamp|j-piece/);
  assert.equal(existsSync(new URL('../img/john-j.png', import.meta.url)), false);
});

test('the hero props are a mirrored pair on purpose: the matterhorn on the left and the time capsule on the right sit at the same height and hug the same gutter', () => {
  assert.equal(declaredAt('.nokia', 90).top, 'var(--my)', 'the time capsule hangs at the same height the matterhorn does');
  assert.equal(declaredAt('.mountain', 90).top, 'var(--my)');
  assert.equal(declaredAt('.capsule', 90)['--my'], 'calc(var(--belfy) - 5rem)', 'both stand on the line of her bottom edge, framing her');
  for (const sel of ['.mountain', '.nokia']) assert.deepEqual([declaredAt(sel, 90).width, declaredAt(sel, 90).height], ['5rem', '5rem'], `${sel} is the same size as its twin`);
  assert.equal(declaredAt('.nokia', 90).right, 'var(--mx)');
  assert.equal(declaredAt('.mountain', 90).left, 'var(--mx)');
  assert.equal(declaredAt('.capsule', 90)['--mx'], 'calc(50% - var(--belfy) / 2 - 7.5rem)', 'both props hug Belfy, mirrored');
});

test('everything sits in one content column: the cards and the note window run in the one column, so their edges line up', () => {
  assert.equal(declared('.win-founder')['max-width'], '45rem', 'the note window is about 720px and centred');
  assert.equal(declared('.tile-wide')['max-width'], undefined);
  assert.equal(declaredAt('.bento', 90)['grid-template-columns'], 'repeat(3,minmax(0,1fr))', 'three equal columns across the column');
});

test('every window and card has one 2px indigo edge with square corners, and the same flat bevel on every bevel button', () => {
  for (const sel of ['.tile', '.window']) {
    const d = declared(sel);
    assert.equal(d.border, '2px solid var(--deep)', `${sel} edge`);
    assert.equal(d['border-radius'], '0', `${sel} corners`);
  }
  assert.equal(declared(':root')['--deep'].toLowerCase(), '#23207a');
  assert.deepEqual(css.match(/--bevel:[^;]*;/g).length, 1, 'one bevel, written once');
});

test('the gap between sections is the same everywhere: 96px or less on a laptop and 80px or less on a phone, half above and half below each section', () => {
  const px = (v) => parseFloat(v) * 16;
  assert.equal(px(declaredAt(':root', 90)['--section']), 48);
  assert.equal(px(declaredAt(':root', 23.4)['--section']), 40);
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
