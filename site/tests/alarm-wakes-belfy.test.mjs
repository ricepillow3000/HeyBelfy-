import { test } from 'node:test';
import assert from 'node:assert/strict';
import { flush } from './boot.mjs';
import { visit } from './alarm-room.mjs';

for (const motion of [true, false]) {
  test(`ringing the alarm wakes Belfy on the hero${motion ? '' : ', with reduced motion too'}: her mood turns to awake and her bubble hops, she stays awake for as long as it rings, then she settles back to happy when you find her (John 2026-12-30)`, async () => {
    const v = visit({ motion });
    assert.equal(v.mood.textContent, undefined);
    v.press('ring');
    assert.deepEqual([v.mood.textContent, v.bubble.dataset.mood], ['awake', 'awake']);
    assert.ok(v.bubble.classList.contains('poked'), 'she hops');
    await flush();
    v.press('phone');
    v.press('ring');
    await flush();
    assert.deepEqual([v.mood.textContent, v.bubble.dataset.mood], ['awake', 'awake'], 'still awake');
    v.press('belfy');
    assert.deepEqual([v.mood.textContent, v.bubble.dataset.mood], ['happy', 'happy'], 'back to happy');
  });
}

test('while it rings she still answers you: touching her on the hero makes her curious, and the alarm keeps ringing', () => {
  const v = visit();
  v.press('ring');
  v.bubble.fire('pointerenter');
  assert.equal(v.mood.textContent, 'curious');
  assert.equal(v.state, 'ringing');
});

const anim = (name, currentTime, more = {}) => ({ [name.startsWith('--') ? 'transitionProperty' : 'animationName']: name, effect: { getComputedTiming: () => ({ iterations: name === 'squish' ? 1 : Infinity }) }, finished: new Promise(() => {}), currentTime, ...more });

test('whatever is moving when you press ring never stops the ring and is left alone: the ease on the button, her squish or her gentle bob', () => {
  for (const name of ['--lift', 'squish', 'bob']) {
    const busy = anim(name, 120);
    const v = visit({ running: [busy] });
    v.press('ring');
    assert.equal(v.state, 'ringing', `it rings in the middle of ${name}`);
    assert.equal(busy.currentTime, 120, `${name} goes on`);
  }
});

test('John 2026-12-23, and John 2026-12-30: tapping her while the alarm rings never starts the phone or her move over, and a second press on ring does not either', () => {
  const running = ['shake', 'flash', 'beep', '--dx-act', '--lift'].map((name) => anim(name, 900));
  const v = visit({ running });
  v.press('ring');
  v.press('ring');
  v.press('phone');
  assert.deepEqual(running.map((a) => a.currentTime), running.map(() => 900), 'the shaking goes on without a jump');
  v.press('belfy');
  assert.deepEqual(running.map((a) => a.currentTime), running.map(() => 900));
  assert.equal(v.state, 'found', 'and the tap reached her');
});
