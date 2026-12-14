import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js } from './source.mjs';

const plain = (s) => s.replace(/<[^>]+>/g, ' ').replace(/&#39;/g, "'").replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
const founder = html.match(/<section class="note"[\s\S]*?<\/section>/)[0];
const grab = (re, from = html) => from.match(re)?.[1];

test('the letter ships only the words John has settled: no hidden draft paragraphs are in the page (they live in copy-for-john.md)', () => {
  assert.doesNotMatch(html, /data-draft|<p[^>]* hidden>/);
  assert.doesNotMatch(plain(html), /helium|floating|floats?\b/i, 'no helium and no floating anywhere in the words');
});

test('the signature line sits at the end of the letter, after the last line of the whole note', () => {
  assert.equal(plain(grab(/<p class="signature">([\s\S]*?)<\/p>/, founder)), 'john');
  assert.ok(founder.indexOf('class="signature"') > founder.indexOf('lmk what you think'), 'after the last line');
});

test('no startup filler anywhere in the words on the page', () => {
  const words = plain(html.replace(/<(script|style)[\s\S]*?<\/\1>/g, ''));
  for (const stock of ['accountability', 'amplifier', 'seamless', 'elevate', 'journey', 'empower', 'leverage', 'unlock', 'revolution', 'cutting-edge', 'next-generation', 'game-chang', 'world-class', 'synergy', 'solution']) {
    assert.ok(!words.toLowerCase().includes(stock), stock);
  }
  assert.match(words, /made by two college students/);
});

test('Belfy no longer flips: the tumble is gone', () => {
  assert.doesNotMatch(css, /tumble/);
  assert.doesNotMatch(js, /tumble/);
});

test('the page is honest: no made up numbers of people and no made up quotes', () => {
  assert.doesNotMatch(plain(html), /\b\d+\s+(friends|comments|visitors|views|fans|members|signatures)\b/i, 'no made up numbers of people');
  assert.doesNotMatch(plain(html), /testimonial|"[^"]*" ?- ?[A-Z][a-z]+ [A-Z]\./, 'no made up quotes');
  assert.match(plain(html), /Belfy is a concept and doesn't exist yet/, 'and it says plainly that she is a concept');
});
