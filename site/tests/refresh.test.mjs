import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const logo = read('../brand/belfy-logo.svg').trim();
const text = html.replace(/<svg[\s\S]*?<\/svg>/g, ' ').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');
const h1 = (html.match(/<h1[^>]*>([\s\S]*?)<\/h1>/) || [])[1] || '';

test('the hero shows the real Peek4 logo, exactly as in brand/', () => {
  assert.ok(html.includes(logo), 'paste brand/belfy-logo.svg into index.html as is, so the page always matches the brand file');
});

test('the logo drawing has no blur filter, so Belfy has no soft glow', () => {
  assert.doesNotMatch(logo, /feGaussianBlur|<filter|filter="/);
});

test('the old teal look and the old seal drawing are gone', () => {
  for (const old of ['#0b6b7a', '#084f5b', '#e6f6f7', '#cdeef0', '#8fd3d9', '#0b4f5c', '#c9d3d8', '#12333a']) {
    assert.ok(!(html + css).toLowerCase().includes(old), `old color ${old} still used: switch to the navy, white and pink brand colors`);
  }
});

test('the page uses the brand colors: Belfy sea blue, ink and cheek pink', () => {
  for (const c of ['#6086f2', '#141c33', '#ff9db8']) {
    assert.ok(css.toLowerCase().includes(c), `style.css should use brand color ${c}`);
  }
});

test('the headline sells a companion, not just an alarm', () => {
  assert.match(h1, /companion|buddy|friend/i, 'the h1 should say Belfy is a companion');
  assert.doesNotMatch(h1, /alarm clock/i, 'the alarm is one feature, keep it out of the h1');
});

test('the page names what she does: hums back, cheers you on, keeps the room company', () => {
  for (const word of [/hums back when you say hi/i, /cheers? you on/i, /night light left on/i]) assert.match(text, word);
  assert.doesNotMatch(text, /small nudges/i, 'the slogan is cut');
});

test('cozy words only, no medical claims', () => {
  assert.doesNotMatch(text, /therap|anxiety|depress|diagnos|\btreats?\b|\bcures?\b|medical|clinical|mental health/i);
});
