import { test } from 'node:test';
import assert from 'node:assert/strict';
import { js } from './source.mjs';
import { boot, node, fakeRive, flush } from './boot.mjs';

const bubbleNode = () => node({
  getAnimations: () => [],
  getBoundingClientRect: () => ({ left: 700, top: 100, right: 1100, bottom: 500, width: 400, height: 400 }),
  querySelector: () => node(),
});

const page = ({ motion = true } = {}) => {
  const bubble = bubbleNode();
  const mood = node();
  const env = boot({ motion, fetch: async () => ({ ok: false }), pieces: { '.win-logo': bubble, '.mood': mood } });
  return { env, bubble, mood };
};

for (const motion of [true, false]) test(`${motion ? 'with motion' : 'with reduced motion'} the bubble button changes her mood: hover curious, hold worried right away, release curious, leave happy`, () => {
  const { bubble, mood } = page({ motion });
  assert.equal(mood.textContent, undefined, 'nothing to say before anyone touches her');
  const says = (word) => assert.deepEqual([mood.textContent, bubble.dataset.mood], [word, word], 'the word and the drawing agree');
  bubble.fire('pointerenter');
  says('curious');
  for (let press = 0; press < 2; press++) {
    bubble.fire('pointerdown', { button: 0 });
    says('worried');
    bubble.fire('pointerup');
    says('curious');
  }
  bubble.fire('pointerleave');
  says('happy');
});

test('a right click or other button does not hold her', () => {
  const { bubble, mood } = page({ motion: false });
  bubble.fire('pointerenter');
  bubble.fire('pointerdown', { button: 2 });
  assert.equal(mood.textContent, 'curious');
});

test('a finger that slides off or is cancelled lets her go', () => {
  const { bubble, mood } = page({ motion: false });
  bubble.fire('pointerenter');
  bubble.fire('pointerdown', { button: 0 });
  bubble.fire('pointercancel');
  assert.equal(mood.textContent, 'curious');
  bubble.fire('pointerdown', { button: 0 });
  bubble.fire('pointerleave');
  assert.equal(mood.textContent, 'happy', 'leaving while held lets go and calms her');
});

test('the keyboard does everything the pointer does, on the bubble itself: focus is curious, Enter or Space held is worried, let go is curious, blur is happy', () => {
  const { bubble, mood } = page({ motion: false });
  bubble.fire('focus');
  assert.equal(mood.textContent, 'curious');
  for (const key of ['Enter', ' ']) {
    bubble.fire('keydown', { key });
    assert.equal(mood.textContent, 'worried', `${JSON.stringify(key)} held`);
    bubble.fire('keyup', { key });
    assert.equal(mood.textContent, 'curious', `${JSON.stringify(key)} let go`);
  }
  bubble.fire('keydown', { key: 'a' });
  assert.equal(mood.textContent, 'curious', 'other keys do nothing');
  bubble.fire('keydown', { key: 'Enter' });
  bubble.fire('blur');
  assert.equal(mood.textContent, 'happy', 'tabbing away lets go and calms her');
  assert.equal(bubble.dataset.mood, 'happy');
});

test('a held key that repeats does not keep re-pressing her', () => {
  const { bubble, mood } = page({ motion: false });
  bubble.fire('keydown', { key: 'Enter' });
  bubble.fire('keyup', { key: 'Enter' });
  bubble.fire('keydown', { key: 'Enter', repeat: true });
  assert.equal(mood.textContent, 'happy', 'a repeat after the release is ignored');
});

test('a poke (a click, a tap or Enter) wiggles her', () => {
  const { bubble } = page({ motion: false });
  bubble.fire('click');
  assert.ok(bubble.classList.contains('poked'), 'the wiggle class is on');
});

test('a poke does not claim a mood the picture does not show: the word stays one of happy, curious, worried', () => {
  const { bubble, mood } = page({ motion: false });
  const seen = new Set();
  for (const ev of [['pointerenter'], ['pointerdown', { button: 0 }], ['click'], ['pointerup'], ['pointerleave'], ['focus'], ['blur']]) {
    bubble.fire(...ev);
    seen.add(mood.textContent);
  }
  assert.deepEqual([...seen].sort(), ['curious', 'happy', 'worried']);
});

test('if Rive cannot start (no WebGL) nothing crashes: the time machine and the clipping stay pictures, no empty canvas is left behind, and the bubble keeps working', async () => {
  const placed = [];
  const picture = (extra) => node({ after(canvas) { canvas.remove = () => { canvas.gone = true; }; placed.push(canvas); }, ...extra });
  const stick = node();
  const machine = node({ firstElementChild: picture() });
  const bubble = bubbleNode();
  const mood = node();
  const env = boot({
    rive: fakeRive({ fail: true }).api,
    fetch: async () => ({ ok: true, arrayBuffer: async () => new ArrayBuffer(8) }),
    lists: { 'img.clip': [picture({ parentElement: stick, getAttribute: () => 'img/seal-swim.png' })] },
    pieces: { '.win-logo': bubble, '.mood': mood, '.time-machine': machine },
  });
  env.windowEvents.load[0]();
  env.appended[0].onload();
  await flush();
  assert.equal(placed.length, 2, 'both were tried');
  assert.ok(placed.every((canvas) => canvas.gone));
  assert.deepEqual([machine, stick].map((box) => box.classList.contains('rive-on')), [false, false]);
  bubble.fire('pointerenter');
  assert.equal(mood.textContent, 'curious');
});

test('nothing in the companion waits on a timer', () => {
  assert.doesNotMatch(js, /setTimeout|setInterval|requestAnimationFrame/);
});
