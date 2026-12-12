import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, js, rule } from './source.mjs';
import { boot, node } from './boot.mjs';

const holder = (kids) => node({ querySelectorAll: () => kids });
const lit = (el) => el.classList.contains('in');
const setup = (motion = true) => {
  const pieces = [node(), node()];
  const holders = pieces.map((p) => holder([p]));
  const env = boot({ motion, lists: { '.reveal': pieces.map((p, i) => Object.assign(p, { parentElement: holders[i] })) } });
  return { ...env, pieces, holders };
};

test('a piece turns on when about 3 percent of its holder shows above a line 10 percent up from the bottom, like heyclicky', () => {
  const { observers, pieces, holders } = setup();
  const reveal = observers.find((o) => holders.every((h) => o.watching.has(h)));
  assert.ok(reveal, 'one observer watches every holder');
  assert.equal(reveal.options.rootMargin, '0px 0px -10% 0px');
  assert.deepEqual([...reveal.options.threshold], [0, 0.03]);
  const tell = (ratio) => reveal.fn([{ target: holders[0], isIntersecting: ratio > 0, intersectionRatio: ratio }]);
  tell(0.02);
  assert.equal(lit(pieces[0]), false, '2 percent is too early');
  tell(0.03);
  assert.equal(lit(pieces[0]), true, '3 percent turns it on');
  tell(0.5);
  assert.equal(lit(pieces[0]), true);
  tell(0.02);
  assert.equal(lit(pieces[0]), false, 'on the way out it turns off again so it replays');
  assert.equal(lit(pieces[1]), false, 'the other holder is untouched');
});

test('with reduced motion nothing is watched and nothing is hidden', () => {
  const { observers, sandbox } = setup(false);
  assert.equal(observers.length, 0);
  assert.equal(sandbox.document.documentElement.classList.contains('js-reveal'), false);
});

test('the late windows wait a beat, and no stagger rule is left for the three small windows that top 8 replaced', () => {
  assert.match(rule('.js-reveal .rv-late'), /transition-delay:\.12s/);
  assert.doesNotMatch(css, /\.trio/);
});

test('the hero intro rises 8px, not 22, so it reads as a soft arrival', () => {
  assert.match(css, /@keyframes enter\{from\{opacity:0;translate:0 8px\}\}/);
});

test('the hero art stays out of the layout until Rive has drawn it, so the page never jumps under a finger', () => {
  assert.match(rule('.logo-body canvas[hidden]'), /display:none/);
});

test('app.js still has no timers and no smooth wheel', () => {
  assert.doesNotMatch(js, /setTimeout|setInterval|requestAnimationFrame/);
});

test('there is no hero seal canvas any more: the smooth seal is a plain svg', () => {
  assert.doesNotMatch(css, /canvas\.hero-seal/);
});
