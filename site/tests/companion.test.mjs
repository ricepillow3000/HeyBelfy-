import { test } from 'node:test';
import assert from 'node:assert/strict';
import { js } from './source.mjs';
import { boot, node, fakeRive } from './boot.mjs';

const bubbleNode = () => node({
  getAnimations: () => [],
  getBoundingClientRect: () => ({ left: 700, top: 100, right: 1100, bottom: 500, width: 400, height: 400 }),
  querySelector: () => node(),
});

const page = ({ motion = true, fail = false, face = 0, email = node() } = {}) => {
  const bubble = bubbleNode();
  const mood = node();
  const fake = fakeRive({ face, fail });
  const env = boot({ motion, rive: fake.api, fetch: async () => ({ ok: false }), pieces: { '.win-logo': bubble, '.mood': mood, '#email': email } });
  const load = () => {
    env.windowEvents.load[0]();
    env.appended[0].onload();
    const belfy = fake.made[0];
    belfy?.options.onLoad();
    return belfy;
  };
  const move = (x, y) => { for (const fn of env.windowEvents.pointermove ?? []) fn({ clientX: x, clientY: y, pointerType: 'mouse' }); };
  return { env, bubble, mood, fake, load, move };
};

test('without Rive (reduced motion) the bubble button still changes her mood: hover curious, hold worried, release curious, leave happy', () => {
  const { bubble, mood, env } = page({ motion: false });
  assert.equal(env.appended.length, 0, 'reduced motion never fetches the player');
  assert.equal(mood.textContent, undefined, 'nothing to say before anyone touches her');
  bubble.fire('pointerenter');
  assert.equal(mood.textContent, 'curious');
  assert.equal(bubble.dataset.mood, 'curious', 'the static face reads the same word');
  bubble.fire('pointerdown', { button: 0 });
  assert.equal(mood.textContent, 'worried');
  assert.equal(bubble.dataset.mood, 'worried');
  bubble.fire('pointerup');
  assert.equal(mood.textContent, 'curious');
  bubble.fire('pointerleave');
  assert.equal(mood.textContent, 'happy');
  assert.equal(bubble.dataset.mood, 'happy');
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

test('with Rive, the bubble writes her hover and down inputs, and the word says worried only once her face has really pouted, after the 1.2 second hold in her state machine', () => {
  const { bubble, mood, load } = page();
  const belfy = load();
  bubble.fire('pointerenter');
  assert.equal(belfy.booleans.hover.value, true, 'hover input on');
  assert.equal(mood.textContent, 'curious');
  bubble.fire('pointerdown', { button: 0 });
  assert.equal(belfy.booleans.down.value, true, 'down input on');
  assert.equal(mood.textContent, 'curious', 'the pout has not started yet, so the word does not claim it');
  belfy.advance(1.1);
  assert.equal(mood.textContent, 'curious', 'still holding on');
  belfy.advance(0.2);
  assert.equal(mood.textContent, 'worried', 'her face has pouted now');
  bubble.fire('keyup', { key: 'Enter' });
  assert.equal(belfy.booleans.down.value, false, 'let go clears down');
  assert.equal(mood.textContent, 'curious', 'the pout eases away at once');
  bubble.fire('pointerleave');
  assert.deepEqual([belfy.booleans.hover.value, belfy.booleans.down.value, mood.textContent], [false, false, 'happy']);
});

test('a hold that is let go early never pouts, and every new hold waits the full 1.2 seconds again', () => {
  const { bubble, mood, load } = page();
  const belfy = load();
  bubble.fire('pointerenter');
  bubble.fire('pointerdown', { button: 0 });
  belfy.advance(1);
  bubble.fire('pointerup');
  belfy.advance(1);
  bubble.fire('pointerdown', { button: 0 });
  belfy.advance(0.5);
  assert.equal(mood.textContent, 'curious', 'the clock started again from zero');
  belfy.advance(0.8);
  assert.equal(mood.textContent, 'worried');
});

test('letting go and pressing again before her next frame still starts the 1.2 second hold from zero', () => {
  const { bubble, mood, load } = page();
  const belfy = load();
  bubble.fire('pointerenter');
  bubble.fire('pointerdown', { button: 0 });
  belfy.advance(1);
  bubble.fire('pointerup');
  bubble.fire('pointerdown', { button: 0 });
  belfy.advance(0.3);
  assert.equal(mood.textContent, 'curious', 'the first hold does not carry over');
  belfy.advance(0.9);
  assert.equal(mood.textContent, 'worried');
});

test('with Rive, what the state machine itself changes wins: her word follows the inputs she really has', () => {
  const { mood, load } = page();
  const belfy = load();
  belfy.booleans.hover.value = true;
  belfy.booleans.hover.handlers.forEach((fn) => fn());
  assert.equal(mood.textContent, 'curious');
  belfy.booleans.down.value = true;
  belfy.booleans.down.handlers.forEach((fn) => fn());
  belfy.advance(1.3);
  assert.equal(mood.textContent, 'worried');
  belfy.booleans.down.value = false;
  belfy.booleans.hover.value = false;
  belfy.booleans.down.handlers.forEach((fn) => fn());
  assert.equal(mood.textContent, 'happy');
});

test('her eyes follow the pointer: the eye group slides toward it a little each frame and never past 4 units across or 3 down', () => {
  const { fake, load, move } = page();
  const belfy = load();
  const eyes = fake.nodes.HoverBlink;
  move(1400, 300);
  belfy.advance(0.016);
  assert.ok(eyes.x > 0.5, `eyes slid right, x is ${eyes.x}`);
  for (let i = 0; i < 80; i++) belfy.advance(0.016);
  assert.ok(eyes.x <= 4.0001 && eyes.x > 3.5, `settles near the limit across: ${eyes.x}`);
  move(100, 900);
  for (let i = 0; i < 80; i++) belfy.advance(0.016);
  assert.ok(eyes.x < -1, `now looking left: ${eyes.x}`);
  assert.ok(eyes.y > 0 && eyes.y <= 3.0001, `and down: ${eyes.y}`);
  move(900, 0);
  for (let i = 0; i < 80; i++) belfy.advance(0.016);
  assert.ok(eyes.y < 0, `and up: ${eyes.y}`);
});

test('before anyone moves the pointer her eyes look down at the email box, so a new visitor sees where to go', () => {
  const email = node({ getBoundingClientRect: () => ({ left: 640, top: 560, right: 900, bottom: 604, width: 260, height: 44 }) });
  const { fake, load } = page({ email });
  const belfy = load();
  for (let i = 0; i < 80; i++) belfy.advance(0.016);
  const eyes = fake.nodes.HoverBlink;
  assert.ok(eyes.y > 1, `the eyes look down at the box: y is ${eyes.y}`);
});

test('the eyes look the way the pointer really is even though her face is tilted: screen right becomes the face\'s own tilted axis', () => {
  const tilt = 0.4424;
  const { fake, load, move } = page({ face: tilt });
  const belfy = load();
  move(1400, 300);
  const eyes = fake.nodes.HoverBlink;
  for (let i = 0; i < 80; i++) belfy.advance(0.016);
  const [sx, sy] = [eyes.x * Math.cos(tilt) - eyes.y * Math.sin(tilt), eyes.x * Math.sin(tilt) + eyes.y * Math.cos(tilt)];
  assert.ok(sx > 3 && Math.abs(sy) < 1.2, `back on the screen the eyes moved right (${sx.toFixed(2)}, ${sy.toFixed(2)})`);
});

test('moving the pointer wakes her up again, so the eyes keep following after she has rested', () => {
  const { env, fake, load, move } = page();
  const belfy = load();
  env.observers[1].fn([{ target: belfy.options.canvas, isIntersecting: true }]);
  assert.equal(belfy.played, 1, 'on screen she plays');
  belfy.advance(3);
  assert.equal(belfy.paused, 1, 'she rests after 2.5 seconds with nothing happening');
  move(1300, 400);
  assert.equal(belfy.played, 2, 'the pointer wakes her');
  belfy.advance(0.016);
  assert.ok(fake.nodes.HoverBlink.x > 0, 'and the eyes move again');
});

test('if Rive cannot start (no WebGL) the page does not crash and the bubble keeps working with its still face', () => {
  const { env, bubble, mood } = page({ fail: true });
  env.windowEvents.load[0]();
  assert.doesNotThrow(() => env.appended[0].onload());
  bubble.fire('pointerenter');
  assert.equal(mood.textContent, 'curious');
  assert.equal(bubble.classList.contains('rive-on'), false, 'the still svg face stays on show');
});

test('nothing in the companion waits on a timer', () => {
  assert.doesNotMatch(js, /setTimeout|setInterval|requestAnimationFrame/);
});
