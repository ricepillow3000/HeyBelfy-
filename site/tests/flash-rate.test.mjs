import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html } from './source.mjs';
import { rulesIn, keyframes } from './css.mjs';

const LIGHT = ['opacity', 'color', 'background', 'background-color', 'fill', 'visibility', 'filter'];
const secs = (t) => (t.endsWith('ms') ? parseFloat(t) / 1000 : parseFloat(t));
const light = (decls) => (decls.opacity !== undefined ? parseFloat(decls.opacity) : LIGHT.some((p) => decls[p] !== undefined) ? 0 : 1);
const pairs = (name, text) => {
  const seq = [1, ...keyframes(name, text).sort((a, b) => a.at[0] - b.at[0]).map((f) => light(f.decls)), 1];
  const steps = seq.slice(1).map((v, i) => Math.sign(v - seq[i])).filter(Boolean);
  const runs = steps.filter((d, i) => d !== steps[i - 1]).length;
  return Math.ceil(runs / 2);
};

export const flashRates = (text) => {
  const found = [];
  for (const rule of rulesIn(text)) {
    for (const one of (rule.decls.animation ?? '').split(/,(?![^(]*\))/).map((a) => a.trim()).filter(Boolean)) {
      const tokens = one.split(/\s+(?![^(]*\))/);
      const times = tokens.filter((t) => /^[\d.]+m?s$/.test(t)).map(secs);
      const name = tokens.find((t) => /^[a-z][\w-]*$/.test(t) && !/^(infinite|linear|ease|ease-in|ease-out|ease-in-out|backwards|forwards|both|none|alternate|reverse|start|end)$/.test(t));
      const times_ = tokens.includes('infinite') ? Infinity : Number(tokens.find((t) => /^\d+(\.\d+)?$/.test(t)) ?? 1);
      const per = times[0] || 0;
      const inOneSecond = per === 0 ? Math.min(times_, 1) : Math.min(times_, 1 / per);
      found.push({ sel: rule.sels.join(), name, rate: pairs(name, text) * inOneSecond });
    }
  }
  return found;
};

const styles = [css, ...[...html.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/g)].map((m) => m[1])];

test('nothing on the page flashes more than 3 times in any second: every animation, looping or one shot, in the css and in Belfy\'s own drawing', () => {
  let seen = 0;
  for (const text of styles) {
    for (const a of flashRates(text)) {
      seen++;
      assert.ok(a.rate <= 3, `${a.sel} runs ${a.name} and flashes ${a.rate} times a second, the limit is 3`);
    }
  }
  assert.ok(seen >= 10, `${seen} animations looked at`);
});

test('the flash counter really bites: a fast flicker, a few more repeats or a longer cycle of changes is caught, a gentle fade is not', () => {
  const frames = '@keyframes f{50%{opacity:.2}}';
  assert.ok(flashRates(`${frames}.a{animation:f .05s steps(1) 12}`)[0].rate > 3, 'twelve flickers in 0.6 s');
  assert.ok(flashRates(`${frames}.a{animation:f .3s steps(1) 2}`)[0].rate <= 3, 'two beeps are fine');
  assert.ok(flashRates(`${frames}.a{animation:f .1s infinite}`)[0].rate > 3, 'an endless fast loop');
  assert.ok(flashRates(`${frames}.a{animation:f 2s infinite}`)[0].rate <= 3, 'a slow endless loop');
  assert.ok(flashRates('@keyframes m{25%{rotate:4deg}}.a{animation:m .05s infinite}')[0].rate === 0, 'moving is not flashing');
});

test('a smooth fade is one change in the light, not a flash for every keyframe: six steps of a linear fade stay at or under the limit, and a real flicker is still caught', () => {
  const fade = '@keyframes f{0%{opacity:0}20%{opacity:.2}40%{opacity:.4}60%{opacity:.6}80%{opacity:.8}100%{opacity:1}}';
  assert.ok(flashRates(`${fade}.a{animation:f 1s linear}`)[0].rate <= 3, 'a six keyframe fade in one second');
  assert.ok(flashRates(`${fade}.a{animation:f 1s linear infinite}`)[0].rate <= 3, 'and the same fade on a loop');
  const flicker = '@keyframes g{0%{opacity:0}20%{opacity:1}40%{opacity:0}60%{opacity:1}80%{opacity:0}100%{opacity:1}}';
  assert.ok(flashRates(`${flicker}.a{animation:g .5s linear 2}`)[0].rate > 3, 'light going down and up again and again is a flash');
});

