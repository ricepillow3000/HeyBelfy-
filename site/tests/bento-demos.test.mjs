import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, sections, motion } from './source.mjs';
import { declared, declaredAt, rulesIn, keyframes } from './css.mjs';

const meet = sections().find((s) => s.cls === 'meet').html;
const tile = (name) => meet.match(new RegExp(`<article class="tile tile-${name} [\\s\\S]*?</article>`))?.[0] ?? '';
const plain = (s) => s.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<[^>]+>/g, ' ').replace(/&#39;/g, "'").replace(/\s+/g, ' ').trim();
const rects = (s) => (s.match(/<rect/g) || []).length;

test('ringing the alarm shakes the 7:00 and flashes the display, with motion on, and the seal noises are speech bubbles, not buttons', () => {
  const shake = rulesIn(motion).find((r) => r.sels.includes('.ringing .clock'));
  assert.ok(shake, 'the clock shakes while its scene is ringing');
  assert.match(shake.decls.animation, /shake \.6s steps\(1\)/);
  const frames = keyframes('shake');
  assert.ok(frames.length >= 4, 'it rattles back and forth');
  assert.ok(frames.every((f) => f.decls.rotate || f.decls.translate), 'a shake uses rotate or translate, never the lift transform');
  assert.match(css, /\.ringing \.clock\{animation:flash \.6s steps\(1\),shake/);
  assert.match(css, /\.ringing \.waves\{/, 'sound waves show while it rings');
  for (const cls of ['.noise']) {
    const d = declared(cls);
    assert.notEqual(d['box-shadow'], 'var(--bevel)', 'a seal noise does not wear a button bevel');
    assert.match(declared('.noise::after')['clip-path'] ?? '', /polygon/, 'it has a speech tail');
  }
  const scene = tile('alarm').match(/<div class="clock-row"[\s\S]*?<\/div>/)[0] + (tile('alarm').match(/<span class="noise[^>]*>[^<]*<\/span>/g) || []).join('');
  assert.equal((scene.match(/class="noise/g) || []).length, 1);
  assert.doesNotMatch(scene, /class="bubble|<button/);
  assert.match(scene, /&ldquo;hm-hm!&rdquo;/);
  assert.equal((scene.match(/<svg class="waves/g) || []).length, 2, 'a wave on each side of the clock');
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
