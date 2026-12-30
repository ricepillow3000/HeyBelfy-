import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, motion } from './source.mjs';
import { keyframes, rulesIn } from './css.mjs';
import { SPOTS, at, fill, moves, part, parts, style } from './alarm-room.mjs';

const calm = css.replace(motion, '');
const names = (n, now) => moves(n, now).map((m) => m.name);

test('John 2026-12-23, now on his drawn phone (John 2026-12-30): ringing the alarm shows it, because she has no bubbles: the phone shakes, the 7:00 flashes and the waves beep, again and again, and only while it rings', () => {
  const waves = parts.filter((n) => /\bwaves\b/.test(n.attrs.class ?? ''));
  assert.equal(waves.length, 2, 'a wave on each side');
  for (const wide of [320, 820, 1440]) {
    const now = at(wide, { alarm: 'ringing' });
    const loop = (name) => [{ name, ms: 800, endless: true }];
    assert.deepEqual(moves(part('alarm-phone'), now), loop('shake'), `${wide}: the phone`);
    assert.deepEqual(moves(part('clock'), now), loop('flash'), `${wide}: the 7:00`);
    for (const wave of waves) assert.deepEqual(moves(wave, now), loop('beep'), `${wide}: the waves`);
    for (const alarm of ['idle', 'found']) for (const n of [part('alarm-phone'), part('clock'), ...waves]) assert.deepEqual(names(n, at(wide, { alarm })), [], `${wide}: quiet while ${alarm}`);
  }
  assert.deepEqual(rulesIn(calm).filter((r) => r.sels.some((sel) => /data-alarm=.?ringing/.test(sel)) && (r.decls.animation || r.decls.transition)), [], 'and nothing moves outside the motion block');
});

test('John 2026-12-30: the sound waves sit beside the phone only while it rings, in every motion setting, and keep their space when they are gone', () => {
  for (const wide of [320, 820, 1440]) for (const motion of [true, false]) for (const wave of parts.filter((n) => /\bwaves\b/.test(n.attrs.class ?? ''))) {
    const look = (alarm) => style(wave, at(wide, { motion, alarm }));
    assert.equal(look('ringing').visibility ?? 'visible', 'visible', `${wide}: ringing`);
    for (const alarm of ['idle', 'found']) assert.deepEqual([look(alarm).visibility, look(alarm).display], ['hidden', look('ringing').display], `${wide}: ${alarm}`);
  }
});

test('John 2026-12-30: ringing and finding her never make the window jump: nothing but Belfy changes its size or place', () => {
  const BOX = ['position', 'top', 'left', 'right', 'bottom', 'inset', 'display', 'width', 'height', 'min-width', 'min-height', 'margin', 'padding', 'float', 'flex', 'gap', 'grid-area', 'grid-template-columns', 'grid-template-rows'];
  for (const wide of [320, 820, 1440]) for (const n of parts.filter((one) => one !== part('belfy-px'))) {
    const box = (alarm, spot) => { const look = style(n, at(wide, { alarm, spot })); return BOX.map((k) => look[k]); };
    for (const alarm of ['ringing', 'found']) for (const spot of SPOTS) assert.deepEqual(box(alarm, spot), box('idle', 'door'), `${wide}: ${n.attrs.class ?? n.tag} while ${alarm}`);
  }
});

test('John 2026-12-23, "where you can see all of her" (John 2026-12-30: when you find her): she comes out of her hiding place with one short move, and with motion allowed only', () => {
  const px = part('belfy-px');
  for (const wide of [320, 1440]) for (const spot of SPOTS) {
    const now = at(wide, { alarm: 'found', spot });
    const { transition = 'none', 'transition-property': props = transition } = style(px, now);
    assert.match(props, /--dx-act|--lift|translate/, `${wide}, ${spot}: she glides out`);
    const time = Math.max(...[...fill(transition, px, now).matchAll(/([\d.]+)(m?s)\b/g)].map(([, n, unit]) => n * (unit === 's' ? 1000 : 1)));
    assert.ok(time > 0 && time <= 1000, `${wide}, ${spot}: it takes ${time}ms`);
    assert.deepEqual(names(px, now).filter((name) => name !== 'none'), [], 'and then she stays');
  }
});

test('the snack.gif window is gone: no seal sits in a window of its own on the desk', () => {
  assert.doesNotMatch(html, /snack\.gif|win-snack|snack-seal/);
  assert.doesNotMatch(css, /win-snack|\.snack\b|snack-seal/);
});

test('a poked toy hops in the motion block only: with reduced motion it just blinks brighter for a moment and never moves', () => {
  assert.deepEqual(rulesIn(calm).filter((r) => r.sels.some((sel) => /\.hop\b/.test(sel))).map((r) => r.decls), [{ animation: 'tap-blink .15s' }]);
  assert.deepEqual(keyframes('tap-blink').map((k) => k.decls), [{ filter: 'brightness(1.6)' }]);
});

test('John 2026-12-30: the bedroom photo stays the same photo while it rings, no dawn and no flash over it, and the old one time ring is gone from the styles', () => {
  for (const wide of [320, 1440]) for (const motion of [true, false]) for (const alarm of ['idle', 'ringing', 'found']) {
    const now = at(wide, { motion, alarm });
    const look = style(part('room'), now);
    assert.deepEqual([look.filter, look.opacity, names(part('room'), now)], [undefined, undefined, []], `${wide}: ${alarm}`);
  }
  assert.deepEqual([keyframes('wake'), keyframes('dawn')], [[], []]);
  assert.doesNotMatch(css, /\.(?:ringing|woke)\b/);
});
