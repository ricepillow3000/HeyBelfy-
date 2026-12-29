import { test } from 'node:test';
import assert from 'node:assert/strict';
import { boot, node, fakeRive, flush } from './boot.mjs';

const page = async () => {
  const fake = fakeRive();
  fake.api.Rive.prototype.stateMachineInputs = () => [];
  const fetch = async (url) => (url.includes('crt') ? { ok: false } : { ok: true, arrayBuffer: async () => new ArrayBuffer(8) });
  const stick = node();
  const clip = node({ parentElement: stick, getAttribute: () => 'img/seal-swim.png' });
  const env = boot({ rive: fake.api, fetch, lists: { 'img.clip': [clip] }, pieces: { '.time-machine': node({ firstElementChild: node({ parentElement: node() }) }) } });
  env.windowEvents.load[0]();
  env.appended[0].onload();
  await flush();
  for (const piece of fake.made) piece.options.onLoad();
  return { env, stick, pieces: fake.made };
};

test('a resting piece that is off screen stays still when the pointer wakes it, and plays when it scrolls back', async () => {
  const { env, stick, pieces } = await page();
  const piece = pieces.find((p) => p.options.artboard === 'Swim');
  piece.advance(3);
  assert.equal(piece.paused, 1, 'it rests');
  stick.fire('pointerenter');
  assert.equal(piece.played, 0, 'never shown, so never played');
  env.observers[1].fn([{ target: piece.options.canvas, isIntersecting: true }]);
  assert.equal(piece.played, 1);
  const before = piece.paused;
  env.observers[1].fn([{ target: piece.options.canvas, isIntersecting: false }]);
  assert.equal(piece.paused, before + 1, 'scrolled away: paused again');
});

test('every piece Rive plays is watched for being on screen: the clipping and the time machine', async () => {
  const { env, pieces } = await page();
  assert.deepEqual(pieces.map((piece) => piece.options.artboard).sort(), ['Swim', 'TimeMachine']);
  for (const piece of pieces) assert.ok(env.observers[1].watching.has(piece.options.canvas), `${piece.options.artboard} is observed`);
});
