import { test } from 'node:test';
import assert from 'node:assert/strict';
import { boot, node, fakeRive, flush } from './boot.mjs';

const pixels = Array.from({ length: 6 }, () => node({ firstElementChild: node({ parentElement: node() }) }));

const page = async () => {
  const fake = fakeRive();
  fake.api.Rive.prototype.stateMachineInputs = () => [];
  const fetch = async (url) => (url.includes('crt') ? { ok: false } : { ok: true, arrayBuffer: async () => new ArrayBuffer(8) });
  const env = boot({ rive: fake.api, fetch, lists: { '.belfy-px': pixels }, pieces: { '.win-logo': node({ getAnimations: () => [], querySelector: () => node() }), '.time-machine': node({ firstElementChild: node({ parentElement: node() }) }) } });
  env.windowEvents.load[0]();
  env.appended[0].onload();
  await flush();
  for (const piece of fake.made) piece.options.onLoad();
  return { env, fake, pieces: fake.made };
};

test('a resting piece that is off screen stays still when the pointer wakes it, and plays when it scrolls back', async () => {
  const { env, pieces } = await page();
  const [piece] = pieces;
  piece.advance(3);
  piece.options.canvas.fire('pointerenter');
  assert.equal(piece.played, 0, 'never shown, so never played');
  env.observers[1].fn([{ target: piece.options.canvas, isIntersecting: true }]);
  assert.equal(piece.played, 1);
  const before = piece.paused;
  env.observers[1].fn([{ target: piece.options.canvas, isIntersecting: false }]);
  assert.equal(piece.paused, before + 1, 'scrolled away: paused again');
});

test('John 2026-12-23: Rive plays the big Belfy, the time machine and the little Belfy in all six rooms, and each one is watched for being on screen', async () => {
  const { env, pieces } = await page();
  assert.deepEqual(pieces.map((piece) => piece.options.artboard ?? 'the big Belfy').sort(), [...Array(6).fill('Belfy'), 'TimeMachine', 'the big Belfy']);
  for (const piece of pieces) assert.ok(env.observers[1].watching.has(piece.options.canvas), `${piece.options.artboard ?? 'Belfy'} is observed`);
});
