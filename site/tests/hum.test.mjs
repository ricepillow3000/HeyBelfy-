import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createSound } from '../sound.js';
import { declared } from './css.mjs';
import { FakeCtx, Filter, Gain, Osc, memory } from './fake-audio.mjs';

const rig = (stored) => {
  const made = [];
  const Mine = class extends FakeCtx { constructor() { super(); made.push(this); } };
  const engine = createSound(Mine, memory(stored));
  return { engine, ctx: () => made[0] };
};
const settle = () => new Promise((r) => setImmediate(r));
const hums = (ctx) => ctx.nodes.filter((n) => n instanceof Osc && n.starts.length && !n.stops.length);
const level = (o) => o.out[0].out[0].gain.calls.find((c) => c[0] === 'lin')?.[1];

test('John 2026-12-22: once the speaker is switched on, a quiet fluorescent hum fills the room, two low tones a hair apart so it slowly breathes', async () => {
  const r = rig();
  r.engine.unlock();
  await settle();
  r.engine.toggle();
  r.engine.toggle();
  r.engine.unlock();
  await settle();
  const on = hums(r.ctx());
  assert.equal(on.length, 2, 'one hum, built once, two tones');
  const hz = on.map((o) => o.frequency.calls.find((c) => c[0] === 'value')[1]);
  for (const f of hz) assert.ok(f >= 100 && f <= 130, `a mains buzz, not a note: ${f} Hz`);
  assert.ok(Math.abs(hz[0] - hz[1]) > 0 && Math.abs(hz[0] - hz[1]) < 1, 'a hair apart, so the hum swells and fades by itself');
  for (const o of on) {
    assert.ok(o.out[0] instanceof Filter && o.out[0].type === 'lowpass', 'muffled like a light behind a ceiling tile');
    const peak = level(o);
    assert.ok(peak > 0 && peak <= 0.08, `barely there, ${peak}`);
    assert.ok(o.out[0].out[0] instanceof Gain && o.out[0].out[0].out[0] === r.ctx().nodes.find((n) => n instanceof Gain), 'goes through the master, so mute silences it');
  }
});

test('a press anywhere never starts the hum: only switching the speaker on does, and switching it off stops it', async () => {
  const r = rig();
  r.engine.unlock();
  await settle();
  r.engine.unlock();
  assert.equal(hums(r.ctx()).length, 0, 'silent until asked');
  r.engine.toggle();
  r.engine.toggle();
  assert.equal(hums(r.ctx()).length, 2);
  r.engine.toggle();
  assert.equal(hums(r.ctx()).length, 0, 'off stops it');
});

test('switching on before the sound has woken up still starts the hum once it wakes', async () => {
  const r = rig('off');
  r.engine.unlock();
  r.ctx().state = 'suspended';
  r.engine.toggle();
  r.engine.unlock();
  await settle();
  assert.equal(hums(r.ctx()).length, 2);
});

test('a saved mute means no hum at all, and turning sound on starts it', async () => {
  const r = rig('off');
  r.engine.unlock();
  await settle();
  assert.equal(hums(r.ctx()).length, 0);
  r.engine.toggle();
  assert.equal(hums(r.ctx()).length, 2);
});

test('John 2026-12-23: the founder photos and the sticker stamps are all sharp and clear, the old film look is gone', () => {
  for (const sel of ['.founder-photo', '.gif img', '.gif video']) assert.equal(declared(sel).filter, undefined, sel);
});
