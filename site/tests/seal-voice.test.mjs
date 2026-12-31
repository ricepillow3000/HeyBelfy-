import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, js } from './source.mjs';
import { createSound, table } from '../sound.js';
import { FakeCtx, Osc, Buf, Gain, memory } from './fake-audio.mjs';
import { visit } from './alarm-room.mjs';

test('Belfy never says her own name: "Bel!" and "Fy!" appear nowhere on the page, in its code or in its sounds', () => {
  const sound = createSound.toString();
  for (const [name, text] of [['index.html', html], ['app.js', js], ['sound.js', sound]]) {
    assert.doesNotMatch(text, /\bBel[!?]|\bFy[!?]|“Bel|“Fy|\bBel\b.{0,8}\bFy\b/, `${name} still has the name catchphrase`);
  }
  assert.doesNotMatch(html, /two-syllable/);
});

const voice = (name) => {
  const made = [];
  const engine = createSound(class extends FakeCtx { constructor() { super(); made.push(this); } }, memory());
  engine.unlock();
  const ctx = made[0];
  const before = ctx.nodes.length;
  engine[name]();
  const nodes = ctx.nodes.slice(before);
  const oscs = nodes.filter((n) => n instanceof Osc && !(n instanceof Buf));
  const freqs = oscs.flatMap((o) => o.frequency.calls.map((c) => c[1]));
  const span = Math.max(...oscs.map((o) => o.stops[0])) - Math.min(...oscs.map((o) => o.starts[0]));
  const peak = Math.max(...nodes.filter((n) => n instanceof Gain).flatMap((g) => g.gain.calls.filter((c) => c[0] === 'lin').map((c) => c[1])));
  return { oscs, freqs, span, peak, nodes };
};

test('the one hum left is a closed mouth hum: WebAudio sines only, a low soft range, short and gentle', () => {
  for (const name of ['hum']) {
    const v = voice(name);
    assert.ok(v.oscs.length >= 1, `${name} has a voice`);
    assert.ok(v.oscs.every((o) => o.type === 'sine'), `${name} is pure sine hum, no square beeps, no triangle bite`);
    assert.equal(v.nodes.some((n) => n instanceof Buf), false, `${name} has no breathy noise, it is a closed mouth hum`);
    assert.ok(Math.min(...v.freqs) >= 120 && Math.max(...v.freqs) <= 900, `${name} stays in a low hum range: ${Math.min(...v.freqs)} to ${Math.max(...v.freqs)}`);
    assert.ok(v.span <= 1.1, `${name} is short: ${v.span.toFixed(2)} s`);
    assert.ok(v.peak <= 0.5, `${name} is gentle: peak ${v.peak}`);
  }
  assert.doesNotMatch(createSound.toString(), /988|1319|1175/, 'the old four note Bel Fy tune is gone');
});

test('the hum rises, a happy hum', () => {
  const rises = (o) => { const f = o.frequency.calls.map((c) => c[1]); return f.at(-1) > f[0]; };
  assert.ok(voice('hum').oscs.every(rises));
});

test('John 2026-12-30, "the alarm will play on your phone": pressing ring the alarm makes the phone ring, not the seal: no hum plays and no seal call is left', () => {
  assert.deepEqual(table.filter(([, sel, name]) => /ring-btn|alarm-phone|belfy/.test(sel) || name === 'call'), []);
  const v = visit();
  v.press('ring');
  assert.equal(v.rings, 1, 'the phone rings');
  assert.equal(v.ctx.nodes.filter((n) => n instanceof Osc && !(n instanceof Buf)).length, 0, 'and nobody hums');
  assert.equal('call' in v.engine, false);
});
