import { test } from 'node:test';
import assert from 'node:assert/strict';
import { boot, node } from './boot.mjs';

const live = ({ rotation = 0, box = { left: 0, top: 0, width: 100, height: 100, right: 100, bottom: 100 }, belfySound } = {}) => {
  const made = [];
  const mood = node();
  const bubble = node({ dataset: {}, getBoundingClientRect: () => box, querySelector: () => node({ after() {} }) });
  const eyes = { x: 0, y: 0 };
  const bools = {};
  const env = boot({ pieces: { '.win-logo': bubble, '.mood': mood }, fetch: () => new Promise(() => {}), belfySound });
  class Rive {
    constructor(o) {
      this.o = o;
      this.heard = {};
      this.paused = false;
      this.viewModelInstance = { boolean: (name) => (bools[name] ??= { value: false, on() {} }) };
      this.artboard = { node: (name) => (name === 'HoverBlink' ? eyes : { rotation }) };
      made.push(this);
    }
    pause() { this.paused = true; }
    play() { this.paused = false; }
    resizeToCanvas() {}
    drawFrame() {}
    cleanup() {}
    on(type, fn) { (this.heard[type] ??= []).push(fn); }
  }
  env.sandbox.rive = { Rive, RuntimeLoader: { setWasmUrl() {}, setWasmFallbackUrl() {} }, EventType: { Advance: 'advance' } };
  env.windowEvents.load[0]();
  env.appended[0].onload();
  made[0].o.onLoad();
  const piece = made[0];
  const advance = (seconds) => !piece.paused && (piece.heard.advance ?? []).forEach((fn) => fn({ data: seconds }));
  const view = (on) => env.observers.filter((o) => o.watching.has(piece.o.canvas)).forEach((o) => o.fn([{ target: piece.o.canvas, isIntersecting: on, intersectionRatio: on ? 1 : 0 }], o));
  view(true);
  const rest = () => advance(2.6);
  const point = (clientX, clientY) => env.windowEvents.pointermove.forEach((fn) => fn({ clientX, clientY }));
  return { env, piece, bubble, mood, eyes, bools, advance, rest, point };
};

test('Belfy on a keyboard: pressing Enter on her real button wakes a resting canvas and turns her face', () => {
  const b = live();
  b.rest();
  assert.equal(b.piece.paused, true, 'she is resting');
  b.bubble.fire('keydown', { key: 'Enter' });
  assert.equal(b.piece.paused, false, 'the button wakes her');
  assert.equal(b.bools.down.value, true, 'the Rive face is told she is held');
});

test('Belfy on a keyboard: holding Space for a moment gives the worried face, letting go calms her, and the next press starts fresh', () => {
  const b = live();
  b.rest();
  b.bubble.fire('keydown', { key: ' ' });
  assert.equal(b.mood.textContent, 'curious');
  b.advance(1.3);
  assert.equal(b.mood.textContent, 'worried');
  assert.equal(b.bubble.dataset.mood, 'worried');
  b.bubble.fire('keyup', { key: ' ' });
  assert.equal(b.bools.down.value, false);
  assert.equal(b.mood.textContent, 'happy');
  b.bubble.fire('keydown', { key: ' ' });
  assert.equal(b.mood.textContent, 'curious', 'a new press does not start already worried');
});

test('Belfy on a keyboard: a key that is only repeating does not restart the hold, and other keys do nothing', () => {
  const b = live();
  b.bubble.fire('keydown', { key: 'Enter' });
  b.advance(1.3);
  b.bubble.fire('keydown', { key: 'Enter', repeat: true });
  assert.equal(b.mood.textContent, 'worried', 'a repeating key keeps the hold');
  b.bubble.fire('keyup', { key: 'a' });
  assert.equal(b.mood.textContent, 'worried', 'a is not a press');
});

test('Belfy on a keyboard: moving focus onto the button wakes her and moving it away lets her calm down', () => {
  const b = live();
  b.rest();
  b.bubble.fire('focus');
  assert.equal(b.piece.paused, false);
  assert.equal(b.mood.textContent, 'curious');
  b.rest();
  b.bubble.fire('blur');
  assert.equal(b.piece.paused, false, 'letting go is a change she shows, so she wakes to show it');
  assert.equal(b.mood.textContent, 'happy');
});

test('Belfy rests again by herself after a key hold, so an idle page still draws nothing', () => {
  const b = live();
  b.rest();
  b.bubble.fire('keydown', { key: 'Enter' });
  b.advance(2.4);
  assert.equal(b.piece.paused, false);
  b.advance(0.2);
  assert.equal(b.piece.paused, true);
});

test('Belfy eyes turn with her face: the cursor offset is rotated by the face, and each eye eases a quarter of the way per frame', () => {
  const b = live({ rotation: Math.PI / 2 });
  b.point(100000, 100000);
  b.advance(0.016);
  assert.ok(Math.abs(b.eyes.x - 0.75) < 1e-6, `x ${b.eyes.x}`);
  assert.ok(Math.abs(b.eyes.y + 1) < 1e-6, `y ${b.eyes.y}`);
  b.advance(0.016);
  assert.ok(Math.abs(b.eyes.x - 1.3125) < 1e-6, `x ${b.eyes.x}`);
  assert.ok(Math.abs(b.eyes.y + 1.75) < 1e-6, `y ${b.eyes.y}`);
});

test('Belfy eyes with a straight face follow the cursor straight', () => {
  const b = live();
  b.point(-100000, 100000);
  b.advance(0.016);
  assert.ok(Math.abs(b.eyes.x + 1) < 1e-6, `x ${b.eyes.x}`);
  assert.ok(Math.abs(b.eyes.y - 0.75) < 1e-6, `y ${b.eyes.y}`);
});

test('Belfy hums once when you come close, not on every move, and again after you leave and come back', () => {
  const hums = [];
  const b = live({ belfySound: { hum: () => hums.push(1) } });
  const move = b.point;
  move(50, 50);
  move(60, 50);
  move(50, 140);
  move(50, 50);
  assert.equal(hums.length, 1, 'one hum while you stay close, even out to the edge of the zone');
  move(50, 200);
  move(50, 50);
  assert.equal(hums.length, 2, 'far away resets her, so coming back hums again');
});

test('holding Enter on Belfy pokes her once: a repeating Enter or Space is cancelled so it can never click again, but the first press and other keys are left alone', () => {
  const b = live();
  const cancelled = [];
  const press = (key, repeat) => b.bubble.fire('keydown', { key, repeat, preventDefault: () => cancelled.push([key, repeat]) });
  press('Enter', false);
  assert.deepEqual(cancelled, [], 'the first press still clicks');
  for (let i = 0; i < 5; i++) press('Enter', true);
  press(' ', true);
  assert.equal(cancelled.length, 6, 'every repeat is cancelled');
  press('Tab', true);
  press('a', true);
  assert.equal(cancelled.length, 6, 'a held Tab or letter is not ours to cancel');
});
