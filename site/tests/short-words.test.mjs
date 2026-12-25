import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html } from './source.mjs';

const plain = (s) => s.replace(/<svg[\s\S]*?<\/svg>/g, ' ').replace(/<[^>]+>/g, ' ').replace(/&#39;/g, "'").replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
const count = (s) => plain(s).split(' ').filter(Boolean).length;
const paragraphs = (s) => [...s.matchAll(/<(p|li)\b[^>]*>([\s\S]*?)<\/\1>/g)].map(([, , text]) => text);
const pitch = html.slice(html.indexOf('<section class="meet"'), html.indexOf('<section class="note"')) + html.slice(html.indexOf('tile-ask'), html.indexOf('</main>'));

test('John 2026-12-25: people read one thing at a time, so no line in the pitch runs past 24 words', () => {
  for (const line of paragraphs(pitch)) assert.ok(count(line) <= 24, `${count(line)} words: "${plain(line)}"`);
});

test('John 2026-12-25: each window makes one point, with 50 words of reading at most', () => {
  for (const tile of pitch.split('class="window-bar"').slice(1)) {
    const words = paragraphs(tile).reduce((sum, line) => sum + count(line), 0);
    assert.ok(words <= 50, `${words} words in "${plain(tile).slice(0, 60)}"`);
  }
});

test('John 2026-12-25: the first screen says it in 36 words, and the small print stays under 40', () => {
  assert.ok(count(html.match(/<p class="lede">[\s\S]*?<\/p>/)[0]) <= 36);
  assert.ok(count(html.match(/<p class="privacy">[\s\S]*?<\/p>/)[0]) < 40);
});

test('John 2026-12-25: no pretend version stamp in the footer', () => {
  assert.doesNotMatch(plain(html), /\bv\d+\.\d+\b(?!\.\d)/);
});

test('John 2026-12-25: the updates window keeps to 75 words of its own, on top of the credit', () => {
  for (const [update] of html.matchAll(/<article class="update">[\s\S]*?<\/article>/g)) {
    const own = paragraphs(update).filter((line) => !/Floor plan:/.test(line)).reduce((sum, line) => sum + count(line), 0);
    assert.ok(own <= 75, `${own} words`);
  }
});
