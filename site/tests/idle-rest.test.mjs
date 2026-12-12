import { test } from 'node:test';
import assert from 'node:assert/strict';
import { boot, node, fakeRive, flush } from './boot.mjs';

const page = async () => {
  const fake = fakeRive();
  const fetch = async (url) => (url.includes('crt') ? { ok: false } : { ok: true, arrayBuffer: async () => new ArrayBuffer(8) });
  const env = boot({ rive: fake.api, fetch, pieces: { '.win-logo': node({ getAnimations: () => [], querySelector: () => node() }) } });
  env.windowEvents.load.at(-1)();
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

test('every piece is watched for being on screen', async () => {
  const { env, pieces } = await page();
  for (const piece of pieces) assert.ok(env.observers[1].watching.has(piece.options.canvas), `${piece.options.artboard ?? 'Belfy'} is observed`);
});
