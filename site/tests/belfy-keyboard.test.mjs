import { test } from 'node:test';
import assert from 'node:assert/strict';
import { anim } from './css.mjs';
import { boot, node } from './boot.mjs';

const live = () => {
  const mood = node();
  const bubble = node({ querySelector: () => node() });
  boot({ pieces: { '.win-logo': bubble, '.mood': mood }, fetch: () => new Promise(() => {}) });
  const says = (word, why) => assert.deepEqual([mood.textContent, bubble.dataset.mood], [word, word], why);
  return { bubble, says };
};

test('Belfy on a keyboard: holding Enter or Space gives the worried face right away, letting go calms her, and the next press works the same', () => {
  for (const key of ['Enter', ' ']) {
    const b = live();
    for (let press = 0; press < 2; press++) {
      b.bubble.fire('keydown', { key });
      b.says('worried', `${JSON.stringify(key)} held`);
      b.bubble.fire('keyup', { key });
      b.says('happy', `${JSON.stringify(key)} let go`);
    }
  }
});

test('Belfy on a keyboard: a key that is only repeating keeps the hold, and other keys do nothing', () => {
  const b = live();
  b.bubble.fire('focus');
  b.bubble.fire('keydown', { key: 'a' });
  b.says('curious', 'a is not a press');
  b.bubble.fire('keydown', { key: 'Enter' });
  b.bubble.fire('keydown', { key: 'Enter', repeat: true });
  b.says('worried', 'a repeating key keeps the hold');
  b.bubble.fire('keyup', { key: 'a' });
  b.says('worried', 'letting go of a is not letting go of her');
});

test('Belfy on a keyboard: moving focus onto the button makes her curious and moving it away lets her calm down, even in the middle of a hold', () => {
  const b = live();
  b.bubble.fire('focus');
  b.says('curious');
  b.bubble.fire('blur');
  b.says('happy');
  b.bubble.fire('focus');
  b.bubble.fire('keydown', { key: 'Enter' });
  b.bubble.fire('blur');
  b.says('happy');
});

test('Belfy settles by herself: her fin waves a few times and stops, it never waves for as long as she is looked at', () => {
  const wave = anim('.win-logo:not([data-mood=happy],[data-mood=worried]) .fin');
  assert.equal(wave.name, 'wave');
  assert.equal(wave.infinite, false);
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
