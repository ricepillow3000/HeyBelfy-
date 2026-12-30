import { test } from 'node:test';
import assert from 'node:assert/strict';
import { sections } from './source.mjs';
import { declared, declaredAt, keyframes } from './css.mjs';

const meet = sections().find((s) => s.cls === 'meet').html;
const tile = (name) => meet.match(new RegExp(`<article class="tile tile-${name} [\\s\\S]*?</article>`))?.[0] ?? '';

test('John 2026-12-30: the shake rattles his phone back and forth, and his two drawn sound waves stand on each side of it', () => {
  const frames = keyframes('shake');
  assert.ok(frames.length >= 4, 'it rattles back and forth');
  assert.ok(frames.every((f) => f.decls.rotate || f.decls.translate), 'a shake uses rotate or translate, never the lift transform');
  const row = tile('alarm').match(/<div class="clock-row"[\s\S]*?<\/div>/)[0];
  assert.equal((row.match(/<button/g) ?? []).length, 1, 'the phone is the one thing to tap here');
  assert.deepEqual([...row.matchAll(/class="(waves l|alarm-phone|clock|waves r)"/g)].map((m) => m[1]), ['waves l', 'alarm-phone', 'clock', 'waves r'], 'a wave on each side of the phone');
  assert.equal((row.match(/\bwaves\b/g) || []).length, 2);
});

test('every card body grows to the bottom of its card; on a laptop desk, shelf and door share one top edge and one height, no stagger', () => {
  assert.equal(declared('.tile-body').flex, '1');
  assert.equal(declared('.bento')['align-items'], undefined, 'the grid itself still stretches, so the alarm and phone cards stay level');
  for (const sel of ['.tile-study', '.tile-cheer', '.tile-checkin']) {
    assert.notEqual(declaredAt(sel, 90)['align-self'], 'start', `${sel} stretches to the row height`);
    assert.equal(declaredAt(sel, 90)['margin-top'], undefined, `${sel} sits on the shared top edge`);
  }
  assert.equal(declaredAt('.tile-body', 90).display, 'flex');
});
