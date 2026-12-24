import { test } from 'node:test';
import assert from 'node:assert/strict';
import { js, css, motion } from './source.mjs';
import { declaredAt, rulesIn } from './css.mjs';
import { boot, node } from './boot.mjs';
import { table } from '../sound.js';

test('the toys answer a tap with a hum and a small spring: the matterhorn and the time machine hum, and all of them and the stickers hop, unless the tap was the end of a drag (John 2026-12-23: the toy phone is a time machine)', () => {
  for (const sel of ['.time-machine', '.mountain']) assert.ok(table.some(([ev, s, name]) => ev === 'click' && s === sel && name === 'hum'), `${sel} hums when tapped`);
  const env = boot();
  const tap = (cls, moved) => {
    const names = cls.split(' ').map((c) => `.${c}`);
    const toy = node({ moved, matches: (sel) => names.includes(sel) });
    const target = { closest: (sel) => (sel.split(', ').some((s) => names.includes(s)) ? toy : null) };
    for (const fn of env.windowEvents.click) fn({ target });
    return [...toy.classList.on];
  };
  for (const cls of ['time-machine', 'mountain', 'px-seal', 'gif', 'prop', 'toy toy-ball', 'toy toy-floppy']) assert.deepEqual(tap(cls), ['hop'], cls);
  assert.deepEqual(tap('toy toy-bin'), ['wobble']);
  assert.deepEqual(tap('toy toy-pc'), ['flicker']);
  assert.deepEqual(tap('mountain', true), [], 'a drag is not a tap');
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.hop'))?.decls.animation, 'hop .45s steps(4,start)', 'the spring is css and only with motion');
});

test('there is something to poke at every width: the matterhorn and the time machine show on a phone (375), a tablet (768) and a laptop (1440), and the time machine is at least 44px to tap', () => {
  for (const rem of [23.4, 48, 90]) {
    assert.notEqual(declaredAt('.time-machine', rem).display, 'none', `${rem}rem: the time machine shows`);
    assert.notEqual(declaredAt('.mountain', rem).display, 'none', `${rem}rem: the matterhorn shows`);
  }
  const machine = declaredAt('.time-machine', 23.4);
  assert.ok(parseFloat(machine['min-width']) * 16 >= 44 && parseFloat(machine['min-height']) * 16 >= 44);
});

test('when you tap her she gives a quick squish, every time, with motion allowed only (John 2026-12-23: no speech bubble pops, she never talks)', () => {
  assert.match(css, /@keyframes poke\{20%\{rotate:calc\(var\(--px,0\) \* 8deg\);scale:calc\(1\.1 - var\(--px,0\) \* var\(--px,0\) \* \.25\) calc\(\.9 - var\(--py,0\) \* var\(--py,0\) \* \.15\)\}50%\{rotate:calc\(var\(--px,0\) \* -4deg\);scale:\.95 1\.05\}80%\{rotate:calc\(var\(--px,0\) \* 2deg\)\}\}/, 'a squish toward the spot you poked');
  assert.equal(rulesIn(css.replace(motion, '')).some((r) => /\bpoke\b/.test(r.decls.animation)), false, 'no squish with reduced motion');
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.win-logo.poked'))?.decls.animation, 'poke .5s var(--spring)');
  assert.match(js, /bubble\.addEventListener\('click', \(\) => \{\n\s*if \(grip\.dragged\) \{\n\s*grip\.dragged = false;\n\s*return;\n\s*\}\n\s*pulse\(bubble, 'poked', 'poke'\);\n\}\);/, 'every tap pulses again, a drag does not');
});

test('the bin and the old computer answer a tap at once, with no slow start', () => {
  assert.match(css, /\.toy-pc\.flicker \.screen\{animation:screen-blink \.4s steps\(1,start\) 2\}/);
  assert.match(css, /\.toy-bin\.wobble\{animation:wobble \.6s steps\(2,start\)\}/);
  assert.match(css, /\.belfy-px\.squish img\{animation:squish \.4s steps\(4,start\)\}/);
});
