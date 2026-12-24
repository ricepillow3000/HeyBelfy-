import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js, motion } from './source.mjs';
import { rulesIn } from './css.mjs';

const animated = (sel) => rulesIn(motion).filter((r) => r.sels.includes(sel)).map((r) => r.decls.animation).filter(Boolean);

test('HB-337, John 2026-12-23: the time machine carries no label box on any screen, and says its piece under the small print', () => {
  assert.doesNotMatch(css, /label-fade/, 'no fade left over for a label');
  assert.doesNotMatch(html, /press me/i, 'nothing on the page says press me');
  assert.doesNotMatch(js, /setTimeout|setInterval|requestAnimationFrame/);
});

test('John 2026-12-23: no hint moves on the first screen, so it is calm: the time machine waits for a tap', () => {
  assert.equal(css.match(/nudge/g).length, 1, 'the only nudge left is the move itself');
  assert.deepEqual([...html.matchAll(/--act:nudge[^>]*><img class="room" src="img\/([\w-]+)\.webp"/g)].map((m) => m[1]), ['place-desk'], 'and only the little Belfy at the desk does it');
  assert.deepEqual(animated('.time-machine').concat(animated('.time-machine img')), [], 'the time machine waits for a tap');
});
