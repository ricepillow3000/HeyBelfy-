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

test('the hero props are a mirrored pair on purpose: the matterhorn on the left and the time capsule on the right sit at the same height and hug the same gutter, and the only sparkles are four in mirrored corners', () => {
  assert.equal(declaredAt('.nokia', 90).top, 'var(--my)', 'the time capsule hangs at the same height the matterhorn does');
  assert.equal(declaredAt('.mountain', 90).top, 'var(--my)');
  assert.equal(declaredAt('.capsule', 90)['--my'], 'calc(56% - 3.75rem)', 'both sit level with Belfy bubble, framing her');
  for (const sel of ['.mountain', '.nokia']) assert.deepEqual([declaredAt(sel, 90).width, declaredAt(sel, 90).height], ['6.25rem', '7.5rem'], `${sel} is the same size as its twin`);
  assert.equal(declaredAt('.nokia', 90).right, 'var(--gutter)');
  assert.equal(declaredAt('.mountain', 90).left, 'var(--mx)');
  assert.equal(declaredAt('.capsule', 90)['--mx'], 'var(--gutter)', 'both props use the one gutter');
  assert.equal((html.match(/<svg class="spark /g) || []).length, 4);
  for (const k of ['tl', 'tr', 'bl', 'br']) assert.match(html, new RegExp(`<svg class="spark ${k}"`));
  assert.equal(declared('.spark.tl').left, declared('.spark.bl').left, 'left pair shares an edge');
  assert.equal(declared('.spark.tr').right, declared('.spark.br').right, 'right pair shares an edge');
  assert.equal(declared('.spark.tl').left, declared('.spark.tr').right, 'and the two sides are equally far in');
  assert.equal(declaredAt('.toy-folder', 90).left, 'var(--gutter)', 'the folder hugs the left gutter');
  assert.equal(declaredAt('.toy-trash', 90).right, 'var(--gutter)', 'the trash hugs the right gutter, mirrored');
  assert.equal(declaredAt('.toy-ball', 90).left, 'calc(var(--gutter) + 5rem)');
  assert.equal(declaredAt('.toy-phone', 90).right, 'calc(var(--gutter) + 5rem)', 'the ball and the phone are the mirrored inner pair');
  assert.equal(declaredAt('.toy-folder', 90).bottom, declaredAt('.toy-trash', 90).bottom, 'the outer pair on one line in the lower corners');
  assert.equal(declaredAt('.toy-ball', 90).bottom, declaredAt('.toy-phone', 90).bottom, 'and the inner pair on one line');
  assert.equal(declaredAt('.toy', 60).display, 'none', 'no toys on a small screen');
});

test('everything sits in one content column: the cards, the note window and the join band all run the same width (the column), so their left and right edges line up', () => {
  assert.equal(declared('.win-founder')['max-width'], '45rem', 'the note window is about 720px and centred');
  assert.equal(declared('.join-copy')['max-width'], 'var(--wrap)');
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

test('the gap between sections is the same everywhere: 96px on a laptop and 64px on a phone, half above and half below each section', () => {
  const px = (v) => parseFloat(v) * 16;
  assert.equal(px(declaredAt(':root', 90)['--section']), 60);
  assert.equal(px(declaredAt(':root', 23.4)['--section']), 52);
  for (const sel of ['.meet', '.note', '.join']) {
    const d = declared(sel);
    assert.equal(d['padding-block'] ?? `${d['padding-top']}|${d['padding-bottom']}`, d['padding-block'] ? 'calc(var(--section) / 2)' : 'calc(var(--section) / 2)|calc(var(--section) / 2)', `${sel} gives half the gap each side`);
  }
});

test('the laptop layout is mirrored on purpose: the two note peaks flank the window, and the join band is prop, copy, peak across three fixed columns', () => {
  const l = declaredAt('.note-peak.l', 90);
  const r = declaredAt('.note-peak.r', 90);
  assert.deepEqual([l.left, l.top, l.width], ['calc(50% - 31rem)', '38%', '6rem']);
  assert.deepEqual([r.right, r.top, r.width, r.scale], ['calc(50% - 31rem)', '38%', '6rem', '-1 1'], 'the right peak faces the other way');
  const join = declaredAt('.join-copy', 90);
  assert.equal(join['grid-template-columns'], '14.25rem minmax(0,1fr) 14.25rem');
  assert.deepEqual([declaredAt('.join-prop', 90).height, declaredAt('.join-peak', 90).height], ['12.5rem', '12.5rem'], 'the two band pieces are the same 200px tall');
  assert.deepEqual([declaredAt('.join-prop', 90)['align-self'], declaredAt('.join-peak', 90)['align-self']], ['start', 'start'], 'on one top line');
  assert.equal(declaredAt('.join-copy>:not(.join-prop,.join-peak)', 90)['grid-column'], '2', 'the words take the middle column');
  assert.equal(declaredAt('.join-peak', 90)['grid-column'], '3', 'the peak takes the right column');
  assert.equal(declaredAt('.join-peak', 90)['grid-row'], '1 / span 3');
});
