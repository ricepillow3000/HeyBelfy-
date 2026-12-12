import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html } from './source.mjs';
import { rulesIn, keyframes } from './css.mjs';

const LIGHT = ['opacity', 'color', 'background', 'background-color', 'fill', 'visibility', 'filter'];
const secs = (t) => (t.endsWith('ms') ? parseFloat(t) / 1000 : parseFloat(t));
const pairs = (name, text) => {
  const frames = keyframes(name, text);
  const seq = ['base'];
  for (const f of [...frames].sort((a, b) => a.at[0] - b.at[0])) seq.push(JSON.stringify(LIGHT.map((p) => f.decls[p] ?? null)));
  seq.push('base');
  return Math.ceil(seq.filter((v, i) => i && v !== seq[i - 1]).length / 2) * (seq.slice(1, -1).some((v) => v !== JSON.stringify(LIGHT.map(() => null))) ? 1 : 0);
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
