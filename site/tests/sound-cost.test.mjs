import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createSound } from '../sound.js';
import { FakeCtx, memory } from './fake-audio.mjs';

const rig = () => {
  const mine = [];
  const Mine = class extends FakeCtx {
    buffers = [];
    constructor() { super(); mine.push(this); }
    createBuffer(...a) { this.buffers.push(a); return super.createBuffer(...a); }
  };
  const engine = createSound(Mine, memory());
  return { engine, ctx: () => mine[0] };
};

test('getting ready costs no noise: the buffer of static is not filled until a sound that needs it plays', () => {
  const r = rig();
  r.engine.prepare();
  assert.equal(r.ctx().buffers.length, 0, 'prepare fills nothing');
  r.engine.unlock();
  r.engine.chime();
  assert.equal(r.ctx().buffers.length, 0, 'a pure tone needs no noise either');
});

test('the first noise sound builds one half second buffer, and every later one reuses it', () => {
  const r = rig();
  r.engine.unlock();
  r.engine.swoosh();
  assert.equal(r.ctx().buffers.length, 1, 'built once, at the first use');
  const [channels, length, rate] = r.ctx().buffers[0];
  assert.equal(channels, 1);
  assert.ok(length <= rate / 2, `${length} samples, at most half a second`);
  r.ctx().currentTime += 5;
  r.engine.wave();
  r.engine.whoosh();
  assert.equal(r.ctx().buffers.length, 1, 'still the one buffer');
});

test('the first hover sound is cheap: unlock plus the greeting builds the half second buffer and nothing bigger', () => {
  const r = rig();
  r.engine.unlock();
  r.engine.wave();
  const samples = r.ctx().buffers.reduce((n, [, length]) => n + length, 0);
  assert.ok(samples <= 22050, `${samples} samples filled`);
});
