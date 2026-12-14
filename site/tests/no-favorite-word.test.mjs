import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js } from './source.mjs';
import { boot, node } from './boot.mjs';

const words = html.replace(/<(script|style)[\s\S]*?<\/\1>/g, '').replace(/<[^>]+>/g, ' ');

test('HB-85: the page never says matterhorn is my favorite word', () => {
  assert.doesNotMatch(words, /favou?rite word/i);
  assert.doesNotMatch(html, /class="aside"|word-note/);
  assert.match(html, /<p class="signature">john<\/p>/, 'my signature stays');
});

test('HB-85: no sticker styles or code are left', () => {
  assert.doesNotMatch(css, /word-note|\.aside/);
  assert.doesNotMatch(js, /word-note|sticker|typed/);
});

test('HB-85: typing matterhorn plants nothing, and a press still plants the flag', () => {
  const mountain = node({ attrs: {}, setAttribute(k, v) { this.attrs[k] = v; } });
  const env = boot({ pieces: { '.mountain': mountain } });
  for (const key of 'matterhorn') env.windowEvents.keydown.forEach((fn) => fn({ key, target: {} }));
  assert.equal(mountain.classList.contains('planted'), false);
  mountain.fire('click');
  assert.equal(mountain.classList.contains('planted'), true);
  assert.equal(mountain.attrs['aria-pressed'], true);
});
