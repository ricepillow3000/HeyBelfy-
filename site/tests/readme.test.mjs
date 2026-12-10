import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const css = readFileSync(new URL('../style.css', import.meta.url), 'utf8');
const text = html.replace(/<script[\s\S]*?<\/script>/g, '').replace(/<style[\s\S]*?<\/style>/g, '').replace(/<[^>]+>/g, ' ');
const readme = html.match(/<section id="readme"[\s\S]*?<\/section>/)?.[0] ?? '';

test('a readme.txt window answers the big questions right after the hero', () => {
  assert.ok(readme, 'add <section id="readme" class="window win-readme">');
  assert.match(readme, /<span class="window-name">readme\.txt<\/span>/);
  assert.match(readme, /<section id="readme" class="window win-readme" aria-label="about belfy">/, 'screen readers hear a region called about belfy');
  assert.match(readme, /<dl class="readme">/, 'question and answer pairs as a definition list');
  assert.match(css, /\.readme\{display:grid;grid-template-columns:max-content 1fr/, 'two neat columns on a laptop');
  assert.ok(html.indexOf('id="readme"') < html.indexOf('id="notes"'), 'readme.txt comes before notes.txt so people see it first');
  const qa = [...readme.matchAll(/<dt>([^<]+)<\/dt>\s*<dd>([^<]+)<\/dd>/g)].map((m) => [m[1], m[2]]);
  assert.deepEqual(qa, [
    ['what is she?', 'a baby-seal robot buddy who cheers you on.'],
    ['what will she do?', 'check in on you, keep you company while you study, say hi on rough days, and run an alarm you have to get up and pet.'],
    ['why make her?', 'some weeks feel heavy. a cute little friend makes them lighter.'],
    ['what&#39;s happening now?', 'she&#39;s a concept. we&#39;re teaching a digital belfy in a simulator first, then building a robot you can hold.'],
    ['what happens next?', 'join the waitlist and watch every step.'],
  ], 'the five lines John approved, in order');
  const words = readme.replace(/<[^>]+>/g, ' ').replace(/readme\.txt/, '').split(/\s+/).filter(Boolean).length;
  assert.ok(words <= 90, `keep it short enough to read in a few seconds, it has ${words} words`);
});

test('no promise about floating, her shape is not decided yet', () => {
  assert.doesNotMatch(text, /\bfloat(s|ing)?\b/i, 'her shape is not decided, so no "float", "floats" or "floating" in what people read');
  assert.doesNotMatch(html, /<title>[^<]*floating|content="[^"]*floating/i, 'nor in the tab title or the Google description');
});

test('the alarm teases kindly instead of shaming', () => {
  assert.doesNotMatch(html, /doing it wrong/i, 'Belfy never shames anyone');
  assert.match(html, /Still using your phone as an alarm clock\? Oops, try again! :\)/);
});

test('the page stays short: no repeats and no lonely last words in the title', () => {
  const build = html.match(/<section id="build"[\s\S]*?<\/section>/)?.[0] ?? '';
  assert.doesNotMatch(build, /simulator/, 'readme.txt already says simulator first, so build-log.txt does not repeat it');
  assert.match(css, /(^|})h1\{[^}]*text-wrap:balance/m, 'balance the title so "on" never sits alone on a line');
});
