import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const logo = read('../brand/belfy-logo.svg').trim();
const text = html.replace(/<svg[\s\S]*?<\/svg>/g, ' ').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');
const h1 = (html.match(/<h1[^>]*>([\s\S]*?)<\/h1>/) || [])[1] || '';

test('the hero shows the real Peek4 seal, line for line as in brand/, and only the paint of the bubble around her is new (John 2026-12-23: see-through glass that fits the room)', () => {
  const drawing = (svg) => svg.replace(/(<stop offset="[^"]+")[^>]*>/g, '$1>').replace(/(<ellipse [^>]*)fill="#(?:23207A|241A48)"/g, '$1');
  const onPage = html.match(/<span class="logo-body">\s*(<svg[\s\S]*?<\/svg>)/)[1];
  assert.equal(drawing(onPage), drawing(logo), 'paste brand/belfy-logo.svg into index.html and change only the bubble paint, so the page always matches the brand file');
});

test('the logo drawing has no blur filter, so Belfy has no soft glow', () => {
  assert.doesNotMatch(logo, /feGaussianBlur|<filter|filter="/);
});

test('the old teal look and the old seal drawing are gone', () => {
  for (const old of ['#0b6b7a', '#084f5b', '#e6f6f7', '#cdeef0', '#8fd3d9', '#0b4f5c', '#c9d3d8', '#12333a']) {
    assert.ok(!(html + css).toLowerCase().includes(old), `old color ${old} still used: switch to the navy, white and pink brand colors`);
  }
});

test('John 2026-12-23: the page uses the cozy brand colors, Belfy sea blue, ink and a soft cheek pink, and the bright ones are out of the palette', () => {
  const palette = css.match(/^:root\{[^}]*\}/)[0].toLowerCase();
  for (const [name, c] of [['sea', '#7f8fe0'], ['ink', '#1f2347'], ['pink', '#ffa9bf']]) assert.ok(palette.includes(`--${name}:${c};`), `${name} is ${c}`);
  for (const bright of ['#6086f2', '#4956d7', '#87a0ff', '#ff9db8']) assert.ok(!palette.includes(bright), `${bright} is an old bright color`);
});

test('the headline sells a companion, not just an alarm', () => {
  assert.match(h1, /companion|buddy|friend/i, 'the h1 should say Belfy is a companion');
  assert.doesNotMatch(h1, /alarm clock/i, 'the alarm is one feature, keep it out of the h1');
});

test('John 2026-12-23: the page names what she does: floats and keeps you company, hums, cheers you on, watches over the room', () => {
  for (const word of [/floats around your room and keeps you company/i, /hear her hum/i, /cheers? you on/i, /watch over the room/i]) assert.match(text, word);
  assert.doesNotMatch(text, /small nudges/i, 'the slogan is cut');
});

test('cozy words only, no medical claims', () => {
  assert.doesNotMatch(text, /therap|anxiety|depress|diagnos|\btreats?\b|\bcures?\b|medical|clinical|mental health/i);
});
