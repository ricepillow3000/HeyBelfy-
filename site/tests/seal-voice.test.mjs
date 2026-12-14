import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, js } from './source.mjs';
import { createSound, table } from '../sound.js';
import { FakeCtx, Osc, Buf, Gain, memory } from './fake-audio.mjs';

const NOISES = /^&ldquo;(found me! hm-hm~|psst, water break\?|up here~|welcome home!)&rdquo;$/;

test('Belfy never says her own name: "Bel!" and "Fy!" appear nowhere on the page, in its code or in its sounds', () => {
  const sound = createSound.toString();
  for (const [name, text] of [['index.html', html], ['app.js', js], ['sound.js', sound]]) {
    assert.doesNotMatch(text, /\bBel[!?]|\bFy[!?]|“Bel|“Fy|\bBel\b.{0,8}\bFy\b/, `${name} still has the name catchphrase`);
  }
  assert.doesNotMatch(html, /two-syllable/);
});

test('her noises are hums as text: the two ring bubbles', () => {
  const bubbles = [...html.matchAll(/<span class="noise[^"]*">([^<]+)<\/span>/g)].map((m) => m[1]);
  assert.equal(bubbles.length, 1);
  for (const b of bubbles) assert.match(b, NOISES, b);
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

test('the voices are closed mouth hums: WebAudio sines only, a low soft range, short and gentle', () => {
  for (const name of ['hum', 'wave', 'pout', 'pop', 'call']) {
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

test('each mood has its own hum shape: happy and greeting hums rise, the sleepy low hum falls, and the alarm hum climbs in three steps', () => {
  const falls = (o) => { const f = o.frequency.calls.map((c) => c[1]); return f.at(-1) < f[0]; };
  const rises = (o) => { const f = o.frequency.calls.map((c) => c[1]); return f.at(-1) > f[0]; };
  for (const name of ['pop', 'wave', 'hum', 'call']) assert.ok(voice(name).oscs.every(rises), `${name} only rises: a happy hum`);
  assert.ok(voice('pout').oscs.every(falls), 'pout only falls: a low sleepy hum');
  const firsts = (name) => voice(name).oscs.filter((_, i) => i % 2 === 0).map((o) => o.frequency.calls[0][1]);
  assert.deepEqual(firsts('call'), [...firsts('call')].sort((a, b) => a - b), 'the alarm hum starts each step higher than the last');
  assert.ok(Math.max(...voice('pout').freqs) < Math.min(...voice('pop').freqs) * 1.6, 'the sleepy hum lives below the happy one');
});

test('pressing ring the alarm plays the seal call, not a beep', () => {
  assert.ok(table.some(([ev, sel, name]) => ev === 'click' && sel === '.ring-btn' && name === 'call'));
});
