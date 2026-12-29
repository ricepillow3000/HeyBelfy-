import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js } from './source.mjs';

const plain = (s) => s.replace(/<[^>]+>/g, ' ').replace(/&#39;/g, "'").replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
const founder = html.match(/<section class="note"[\s\S]*?<\/section>/)[0];

test('the letter ships only the words John has settled: no hidden draft paragraphs are in the page (they live in copy-for-john.md)', () => {
  assert.doesNotMatch(html, /data-draft|<p[^>]* hidden>/);
  assert.doesNotMatch(plain(html), /helium/i, 'no helium anywhere in the words');
});

test('my letter ends on its last line and my song sits under it', () => {
  assert.match(founder, /lmk what you think[\s\S]*class="drawn song"/);
});

test('no startup filler anywhere in the words on the page, and John 2026-12-27: it says who makes her in plain words', () => {
  const words = plain(html.replace(/<(script|style)[\s\S]*?<\/\1>/g, ''));
  for (const stock of ['accountability', 'amplifier', 'seamless', 'elevate', 'journey', 'empower', 'leverage', 'unlock', 'revolution', 'cutting-edge', 'next-generation', 'game-chang', 'world-class', 'synergy', 'solution']) {
    assert.ok(!words.toLowerCase().includes(stock), stock);
  }
  assert.match(words, /made by john, mj & ritojit, college students/);
});

test('Belfy never flips or spins, on screen or in words: we do not know that she can (John 2026-12-24)', () => {
  assert.doesNotMatch(css, /tumble/);
  assert.doesNotMatch(js, /tumble/);
  const turns = [...css.matchAll(/--turn:(-?[\d.]+)deg/g)].map(([, deg]) => Math.abs(deg));
  assert.ok(turns.length && Math.max(...turns) <= 15, `she only tilts a little: ${turns}`);
  assert.doesNotMatch(html, /\bspin|\bflips?\b(?! [lr]")|somersault|twirl/i);
});

test('the page is honest: no made up numbers of people and no made up quotes', () => {
  assert.doesNotMatch(plain(html), /\b\d+\s+(friends|comments|visitors|views|fans|members|signatures)\b/i, 'no made up numbers of people');
  assert.doesNotMatch(plain(html), /testimonial|"[^"]*" ?- ?[A-Z][a-z]+ [A-Z]\./, 'no made up quotes');
  assert.match(plain(html), /Belfy is a prototype and can't float yet\./, 'John 2026-12-27: and it says plainly what she cannot do yet');
});
