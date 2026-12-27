import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js } from './source.mjs';
import { boot, node } from './boot.mjs';
import { readFileSync } from 'node:fs';

const sound = readFileSync(new URL('../sound.js', import.meta.url), 'utf8');

const words = html.replace(/<(script|style)[\s\S]*?<\/\1>/g, '').replace(/<[^>]+>/g, ' ');

test('HB-85: the page never says matterhorn is my favorite word', () => {
  assert.doesNotMatch(words, /favou?rite word/i);
  assert.doesNotMatch(html, /class="aside"|word-note/);
  assert.match(html, /lmk what you think/, 'my note stays');
});

test('HB-85: no sticker styles or code are left', () => {
  assert.doesNotMatch(css, /word-note|\.aside/);
  assert.doesNotMatch(js, /word-note|sticker|typed/);
});

test('HB-85: typing matterhorn does nothing; John 2026-12-27: the mountain and its flag are gone from the page, the styles, the code and the sounds', () => {
  const page = node();
  const env = boot({ pieces: { '.mountain': page } });
  for (const key of 'matterhorn') env.windowEvents.keydown.forEach((fn) => fn({ key, target: {} }));
  assert.deepEqual([...page.classList.on], [], 'nothing is planted');
  assert.deepEqual(page.heard, {}, 'and no code listens to a mountain');
  for (const [name, text] of [['page', html], ['styles', css], ['code', js], ['sounds', sound]]) assert.doesNotMatch(text, /matterhorn|mountain|planted|yodel/i, `the ${name} still has the mountain`);
});
