import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html } from './source.mjs';
import { rulesIn, keyframes } from './css.mjs';

const LIGHT = ['opacity', 'color', 'background', 'background-color', 'fill', 'visibility', 'filter'];
const secs = (t) => (t.endsWith('ms') ? parseFloat(t) / 1000 : parseFloat(t));
const lum = (v = '') => {
  const hex = v.match(/#([\da-f]{6}|[\da-f]{3})\b/i)?.[1];
  const rgb = hex ? (hex.length === 3 ? [...hex].map((c) => c + c) : hex.match(/../g)).map((h) => parseInt(h, 16)) : v.match(/rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)/)?.slice(1).map(Number);
  return rgb ? 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2] : NaN;
};
const light = (decls) => [decls.opacity !== undefined ? parseFloat(decls.opacity) : 1, LIGHT.slice(1).map((p) => decls[p] ?? '').join('|'), lum(['color', 'background', 'background-color', 'fill'].map((p) => decls[p]).find(Boolean))];
const runs = (steps) => steps.filter(Boolean).filter((d, i, kept) => d !== kept[i - 1]).length;
const pairs = (name, text, base, loops) => {
  const frames = keyframes(name, text).sort((a, b) => a.at[0] - b.at[0]);
  const ends = (at) => frames.some((f) => f.at.includes(at)) ? [] : [light(base)];
  const run = [...ends(0), ...frames.map((f) => light(f.decls)), ...ends(100)];
  const seq = loops > 1 ? [...run, run[0]] : run;
  const fade = runs(seq.slice(1).map(([o], i) => Math.sign(o - seq[i][0])));
  const tint = runs(seq.slice(1).map(([, k, l], i) => (k === seq[i][1] ? 0 : Math.sign(l - seq[i][2]) || `swap${i}`)));
  return Math.ceil(Math.max(fade, tint) / 2);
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
      found.push({ sel: rule.sels.join(), name, rate: pairs(name, text, rule.decls, times_) * inOneSecond });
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


test('a light flicker hiding under a colour fade is still caught: the light going out and back four times while the background slowly brightens', () => {
  const stops = [0, 12.5, 25, 37.5, 50, 62.5, 75, 87.5, 100].map((at, i) => `${at}%{opacity:${i % 2};background:#${String(i).repeat(3)}}`).join('');
  assert.ok(flashRates(`@keyframes h{${stops}}.a{animation:h 1s linear}`)[0].rate > 3, 'four light pulses in 1 s under a rising background');
});

test('a colour flicker counts like a light flicker: black and white swapping four times in one second is caught, one gentle colour change is not', () => {
  const swap = '@keyframes c{0%{background:#000}50%{background:#fff}100%{background:#000}}';
  assert.ok(flashRates(`${swap}.a{animation:c .25s linear 4}`)[0].rate > 3, 'four black and white cycles in 1 s');
  assert.ok(flashRates('@keyframes d{to{background:#fff}}.a{animation:d 1s}')[0].rate <= 3, 'one colour change in a second');
});

test('a smooth colour fade is one change in the light: six steps from black to white in a second stay at or under the limit, and going dark and bright again is still caught', () => {
  const fade = '@keyframes f{0%{background:#000}20%{background:#333}40%{background:#666}60%{background:#999}80%{background:#ccc}100%{background:#fff}}';
  assert.ok(flashRates(`${fade}.a{animation:f 1s linear}`)[0].rate <= 3, 'a six keyframe colour fade in one second');
  const flicker = '@keyframes g{0%{background:#000}25%{background:rgb(255,255,255)}50%{background:#000}75%{background:#fff}100%{background:#000}}';
  assert.ok(flashRates(`${flicker}.a{animation:g .5s linear 2}`)[0].rate > 3, 'dark, bright, dark, bright, twice in one second');
});

test('six digit colours are read whole: a slow fade from #000000 to #282828 is one change, not a flicker', () => {
  const fade = '@keyframes f{0%{background:#000000}20%{background:#080808}40%{background:#101010}60%{background:#181818}80%{background:#202020}100%{background:#282828}}';
  assert.ok(flashRates(`${fade}.a{animation:f 1s linear}`)[0].rate <= 3, 'a six digit colour fade in one second');
});

test('a keyframe that starts and ends on its own colour adds no change around it: the same background from start to end never flashes', () => {
  assert.equal(flashRates('@keyframes f{from{background:#000}to{background:#000}}.a{background:#000;animation:f .2s linear infinite}')[0].rate, 0, 'nothing changes');
  assert.ok(flashRates('@keyframes g{0%{background:#000}50%{background:#fff}100%{background:#000}}.a{animation:g .2s linear infinite}')[0].rate > 3, 'a fast black and white loop is still caught');
});
