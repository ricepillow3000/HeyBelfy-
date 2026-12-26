import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, motion } from './source.mjs';
import { declared, keyframes, rulesIn } from './css.mjs';
import { boot, node } from './boot.mjs';

const calm = css.replace(motion, '');
const scene = html.match(/<div class="tile-body ring-scene">[\s\S]*?<\/article>/)?.[0] ?? '';

test('John 2026-12-23, and 2026-12-25 for the drawn room: ringing the alarm shows it, now that she has no bubbles: the clock flashes and shakes, the waves beep and the bedroom gets bright like dawn, then dark again', () => {
  assert.match(scene, /class="clock">7:00<span>am<\/span>/);
  assert.match(scene, /<img class="room" src="img\/room-bed\.svg"/, 'the bedroom is in the part that rings');
  assert.match(scene, /class="[^"]*\bwaves\b/);
  assert.ok(html.indexOf('ring-scene') > html.indexOf('id="alarm"'), 'it lives in the alarm card');
  assert.equal(declared('.ringing .clock', motion).animation, 'flash .6s steps(1),shake .6s steps(1)');
  assert.equal(declared('.ringing .waves', motion).animation, 'beep .3s steps(1) 2');
  assert.equal(declared('.ringing .room', motion).animation, 'dawn 3.6s ease-in-out');
  assert.deepEqual(keyframes('dawn').map((k) => [k.at, k.decls.filter]), [[[0, 100], 'none'], [[30, 80], 'brightness(1.15)']]);
  assert.doesNotMatch(calm, /\.ringing/, 'no ringing styles outside the motion block');
});

const spot = { '--dx-act': 'calc((var(--px) - var(--bx)) * var(--u))', '--lift': 'calc((var(--by) - var(--py)) * var(--u))' };
const hiding = '.tile-alarm .belfy-px:not(:focus-visible)';

test('John 2026-12-25: she hides behind the nightstand in the bedroom, and while the alarm rings she hops out where you can see all of her, stays a while and hops back the same way', () => {
  const at = Object.fromEntries([...scene.match(/<div class="place" style="([^"]*)"><img class="room" src="img\/room-bed\.svg"[^>]*><button class="belfy-px"/)[1].matchAll(/--(\w+):(\d+)/g)].map(([, name, n]) => [name, +n]));
  assert.ok(at.px < at.bx && at.py < at.by, 'her spot is out in the room and higher than where she hides');
  const [, bottom] = declared(hiding, calm)['clip-path'].match(/^inset\(\S+ \S+ ([\d.]+)% /);
  assert.ok(+bottom > 0, 'the nightstand covers part of her until it rings');
  assert.match(declared('.ringing .belfy-px', motion).animation, /^wake 3\.6s /, 'as long as the room is bright');
  const steps = keyframes('wake');
  assert.deepEqual(steps.map((k) => k.at), [[15, 94], [22, 87]], 'the way back is the way out, played backwards');
  const [hop, out] = steps.map((k) => k.decls);
  assert.equal(out['clip-path'], 'inset(-200%)', 'all of her shows at her spot');
  assert.deepEqual({ '--dx-act': out['--dx-act'], '--lift': out['--lift'] }, spot, 'she stays at her spot in the middle');
  assert.equal(hop['--lift'], 'calc((var(--by) - var(--py) + 12) * var(--u))', 'a hop: she goes higher than the spot first');
  assert.equal(steps.some((k) => k.at.includes(0) || k.at.includes(100)), false, 'she starts and ends in her hiding place');
});

test('the snack.gif window is gone: no seal sits in a window of its own on the desk', () => {
  assert.doesNotMatch(html, /snack\.gif|win-snack|snack-seal/);
  assert.doesNotMatch(css, /win-snack|\.snack\b|snack-seal/);
});

test('a poked toy hops in the motion block only: with reduced motion it just blinks brighter for a moment and never moves', () => {
  assert.deepEqual(rulesIn(calm).filter((r) => r.sels.some((sel) => /\.hop\b/.test(sel))).map((r) => r.decls), [{ animation: 'tap-blink .15s' }]);
  assert.deepEqual(keyframes('tap-blink').map((k) => k.decls), [{ filter: 'brightness(1.6)' }]);
});

test('John 2026-12-23: with reduced motion the bedroom photo is normal at first, stays bright after the first press and goes back after the second', () => {
  const ringScene = node({ getAnimations: () => [] });
  const ring = node();
  boot({ motion: false, pieces: { '.ring-scene': ringScene, '.ring-btn': ring, '.win-logo': node({ getAnimations: () => [] }) } });
  const light = () => Object.assign({}, declared('.room', calm), ringScene.classList.contains('woke') ? declared('.woke .room', calm) : {}).filter ?? 'none';
  assert.equal(light(), 'none', 'normal at first');
  ring.fire('click');
  assert.equal(light(), 'brightness(1.15)', 'the first press lights it');
  ring.fire('click');
  assert.equal(light(), 'none', 'the second press turns it back');
});

test('John 2026-12-23: with reduced motion the first press shows all of her at her spot with no hop, and the second press hides her again', () => {
  const ringScene = node({ getAnimations: () => [] });
  const ring = node();
  boot({ motion: false, pieces: { '.ring-scene': ringScene, '.ring-btn': ring, '.win-logo': node({ getAnimations: () => [] }) } });
  const look = () => {
    const seen = rulesIn(calm).filter((r) => r.sels.includes(hiding) || (ringScene.classList.contains('woke') && r.sels.includes('.tile-alarm .woke .belfy-px')));
    const { 'clip-path': clip, '--dx-act': across, '--lift': lift, animation } = Object.assign({}, ...seen.map((r) => r.decls));
    return { clip, across, lift, animation };
  };
  const hidden = look();
  assert.match(hidden.clip, /^inset\(/, 'behind the nightstand at first');
  assert.equal(hidden.across, undefined);
  ring.fire('click');
  assert.deepEqual(look(), { clip: 'none', across: spot['--dx-act'], lift: spot['--lift'], animation: undefined }, 'the first press shows all of her');
  ring.fire('click');
  assert.deepEqual(look(), hidden, 'the second press hides her again');
});
