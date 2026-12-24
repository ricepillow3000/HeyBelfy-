import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, motion } from './source.mjs';
import { declared } from './css.mjs';
import { boot, node, flush } from './boot.mjs';

const wake = ({ animations = true } = {}) => {
  const ends = [];
  const running = animations ? [1].map(() => ({ animationName: 'flash', effect: { getComputedTiming: () => ({ iterations: 1 }) }, finished: new Promise((done) => ends.push(done)), currentTime: 5 })) : [];
  const scene = node({ getAnimations: () => (scene.classList.contains('ringing') ? running : []) });
  const bubble = node({ getAnimations: () => [] });
  const mood = node();
  const ring = node();
  const card = node();
  const word = node();
  const env = boot({ pieces: { '.ring-scene': scene, '.win-logo': bubble, '.mood': mood, '.ring-btn': ring, '.alarm-mood': card, '.alarm-word': word } });
  return { env, scene, bubble, mood, ring, ends, running, card, word };
};

test('ringing the alarm wakes Belfy on the hero: her mood turns to awake and her bubble hops, then she settles back to happy when the ringing ends', async () => {
  const w = wake();
  assert.equal(w.mood.textContent, undefined);
  w.ring.fire('click');
  assert.equal(w.mood.textContent, 'awake');
  assert.equal(w.bubble.dataset.mood, 'awake');
  assert.ok(w.bubble.classList.contains('poked'), 'she hops');
  assert.ok(w.scene.classList.contains('ringing'));
  w.ends.forEach((done) => done());
  await flush();
  assert.equal(w.mood.textContent, 'happy', 'back to happy');
  assert.equal(w.bubble.dataset.mood, 'happy');
});

test('ringing again while it rings starts the ringing over from the start', () => {
  const w = wake();
  w.ring.fire('click');
  w.running[0].currentTime = 400;
  w.ring.fire('click');
  assert.equal(w.running[0].currentTime, 0, 'the animations go back to their first frame');
});

test('with reduced motion nothing animates, so she stays awake until you touch her, and then she answers that', () => {
  const w = wake({ animations: false });
  w.ring.fire('click');
  assert.equal(w.mood.textContent, 'awake');
  assert.equal(w.bubble.dataset.mood, 'awake');
  w.bubble.fire('pointerenter');
  assert.equal(w.mood.textContent, 'curious');
});


test('a css transition that is running when you press (the press or focus ease on the button) never stops the ring: only css animations count as already running, on every press', () => {
  const transition = { transitionProperty: 'transform', effect: { getComputedTiming: () => ({ iterations: 1 }) }, finished: new Promise(() => {}), currentTime: 3 };
  const scene = node({ getAnimations: () => [transition] });
  const ring = node();
  boot({ pieces: { '.ring-scene': scene, '.ring-btn': ring, '.win-logo': node({ getAnimations: () => [] }) } });
  ring.fire('click');
  assert.ok(scene.classList.contains('ringing'), 'the alarm rings even with a transition in flight');
  assert.equal(transition.currentTime, 3, 'and the transition is left alone');
});

const anim = (animationName, currentTime, end = Infinity) => ({ animationName, effect: { getComputedTiming: () => ({ iterations: 1 }) }, finished: new Promise(() => {}), currentTime, end });
const over = (a) => a.currentTime >= a.end;

test('pressing the alarm while bedroom Belfy is mid squish still starts the ring, and the ring css cancels her squish, so only the ring animations are left', () => {
  const squish = anim('squish', 120);
  const flight = anim('wake', 0);
  const scene = node({ getAnimations: () => (scene.classList.contains('ringing') ? [flight] : [squish]) });
  const ring = node();
  boot({ pieces: { '.ring-scene': scene, '.ring-btn': ring, '.win-logo': node({ getAnimations: () => [] }) } });
  ring.fire('click');
  assert.ok(scene.classList.contains('ringing'), 'the alarm rings');
  assert.equal(declared('.ringing .belfy-px img', motion).animation, 'none', 'the real css turns her squish off while ringing');
  assert.ok(css.indexOf('.ringing .belfy-px img{') > css.indexOf('.belfy-px.squish img{'), 'and it comes after the squish rule, so it wins');
});

test('John 2026-12-23: tapping her while the alarm rings never starts her hop, the dawn or the clock over', () => {
  const [flight, dawn, flash] = ['wake', 'dawn', 'flash'].map((name) => anim(name, 0));
  const scene = node({ getAnimations: () => (scene.classList.contains('ringing') ? [flight, dawn, flash] : []) });
  const px = node({ getAnimations: () => [flight] });
  const ring = node();
  const env = boot({ pieces: { '.ring-scene': scene, '.ring-btn': ring, '.win-logo': node({ getAnimations: () => [] }) } });
  ring.fire('click');
  for (const a of [flight, dawn, flash]) a.currentTime = 900;
  for (const fn of env.windowEvents.click) fn({ target: { closest: (sel) => (sel === '.belfy-px' ? px : null) } });
  assert.ok(px.classList.contains('squish'), 'the tap reached her');
  assert.deepEqual([flight.currentTime, dawn.currentTime, flash.currentTime], [900, 900, 900]);
  assert.ok(scene.classList.contains('ringing'), 'and it keeps ringing');
});

test('a second press restarts every ring animation, also the ones that already finished, such as the clock flash that ends after 0.6s (John 2026-12-23: the bedroom gets bright now too)', () => {
  const flash = anim('flash', 0, 600);
  const dawn = anim('dawn', 0, 3600);
  const scene = node({ getAnimations: () => (scene.classList.contains('ringing') ? [flash, dawn].filter((a) => !over(a)) : []) });
  const ring = node();
  boot({ pieces: { '.ring-scene': scene, '.ring-btn': ring, '.win-logo': node({ getAnimations: () => [] }) } });
  ring.fire('click');
  flash.currentTime = 600;
  dawn.currentTime = 1000;
  assert.deepEqual(scene.getAnimations(), [dawn], 'the flash is over and no longer listed, like a real browser');
  ring.fire('click');
  assert.deepEqual([flash.currentTime, dawn.currentTime], [0, 0], 'the whole ring starts over');
});
