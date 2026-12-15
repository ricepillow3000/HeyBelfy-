import { test } from 'node:test';
import assert from 'node:assert/strict';
import { js, css, outsideMedia, motion } from './source.mjs';
import { declaredAt, rulesIn } from './css.mjs';
import { table } from '../sound.js';

test('the hero toys answer a tap with a hum and a small spring: the matterhorn and the time capsule hum (the ball already squishes), and all of them hop with motion allowed', () => {
  for (const sel of ['.nokia', '.mountain']) assert.ok(table.some(([ev, s, name]) => ev === 'click' && s === sel && name === 'hum'), `${sel} hums when tapped`);
  assert.match(js, /const toy = e\.target\.closest\('\.prop, \.nokia, \.mountain, \.px-seal, \.toy'\);\n\s*if \(toy && !toy\.moved\) pulse\(toy, \.\.\.\(toy\.matches\('\.toy-bin'\) \? \['wobble', 'wobble'\] : toy\.matches\('\.toy-pc'\) \? \['flicker', 'screen-blink'\] : \['hop', 'hop'\]\)\);\n\s*if \(toy\) toy\.moved = false;/, 'a tap that was not a drag makes the toy hop, and the click clears the drag flag');
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.hop'))?.decls.animation, 'hop .45s steps(4,start)', 'the spring is css and only with motion');
});

test('there is something to poke at every width: the matterhorn and the time capsule show on a phone (375), a tablet (768) and a laptop (1440), each at least 44px to tap', () => {
  for (const rem of [23.4, 48, 90]) {
    assert.notEqual(declaredAt('.nokia', rem).display, 'none', `${rem}rem: the time capsule shows`);
    assert.notEqual(declaredAt('.mountain', rem).display, 'none', `${rem}rem: the matterhorn shows`);
  }
  const nokia = declaredAt('.nokia', 23.4);
  assert.ok(parseFloat(nokia['min-width']) * 16 >= 44 && parseFloat(nokia['min-height']) * 16 >= 44);
});

test('her mood is a hum bubble, not a readout: it says mmm~ and changes with her mood, and when you tap her she gives a quick squish and the bubble pops, every time, with motion allowed only', () => {
  const hum = (mood) => css.match(new RegExp(String.raw`\.win-logo\[data-mood=${mood}\]~\.belfy-hum \.hum::before\{content:"([^"]+)"!important\}`))?.[1];
  assert.equal(outsideMedia.match(/\.belfy-hum \.hum::before\{content:"([^"]+)"\}/)[1], 'mmm~');
  assert.deepEqual(['curious', 'worried', 'awake'].map(hum), ['hm?', 'hmm...', 'hm-hm!']);
  assert.match(css, /@keyframes poke\{20%\{rotate:calc\(var\(--px,0\) \* 8deg\);scale:calc\(1\.1 - var\(--px,0\) \* var\(--px,0\) \* \.25\) calc\(\.9 - var\(--py,0\) \* var\(--py,0\) \* \.15\)\}50%\{rotate:calc\(var\(--px,0\) \* -4deg\);scale:\.95 1\.05\}80%\{rotate:calc\(var\(--px,0\) \* 2deg\)\}\}/, 'a squish toward the spot you poked');
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.win-logo.poked~.belfy-hum'))?.decls.animation, 'bubble-pop .45s steps(4) backwards');
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.win-logo.poked'))?.decls.animation, 'poke .5s var(--spring)');
  assert.match(js, /bubble\.addEventListener\('click', \(\) => \{\n\s*if \(grip\.dragged\) \{\n\s*grip\.dragged = false;\n\s*return;\n\s*\}\n\s*pulse\(bubble, 'poked', 'poke'\);\n\}\);/, 'every tap pulses again, a drag does not');
});
