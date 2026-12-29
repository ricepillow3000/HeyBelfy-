import test from 'node:test';
import assert from 'node:assert/strict';
import { css, html, js } from './source.mjs';
import { declaredAt } from './css.mjs';

const note = html.slice(html.indexOf('<section class="note"'), html.indexOf('</section>', html.indexOf('<section class="note"')));
const panel = (id) => { const from = note.indexOf(`id="${id}"`); const next = note.indexOf('role="tabpanel"', note.indexOf('role="tabpanel"', from) + 1); return note.slice(from, next === -1 ? note.indexOf('<div class="tile tile-ask') : next); };

test('HB-355: the notes window has two tabs like an old file browser, john first and mj second, in bold (John 2026-12-27: only normal and bold)', () => {
  const tabs = [...note.matchAll(/<button class="bevel note-tab" type="button" role="tab" id="tab-(\w+)" aria-controls="letter-(\w+)" aria-selected="(true|false)"/g)].map((m) => [m[1], m[2], m[3]]);
  assert.deepEqual(tabs, [['john', 'john', 'true'], ['mj', 'mj', 'false']], 'two tabs in a role="tablist": john open, mj next');
  assert.match(note, /role="tablist"/);
  assert.match(note, /id="letter-mj" role="tabpanel" aria-labelledby="tab-mj" hidden/, 'mj\'s note waits hidden until his tab is picked');
  for (const rem of [23.4, 90]) {
    const tab = { ...declaredAt('.bevel', rem), ...declaredAt('.note-tab', rem) };
    assert.equal(tab['font-size'], '1rem', 'John 2026-12-27, "the updates to exactly match": the tab words are the size of the page words');
    assert.deepEqual([tab['font-weight'], tab['text-shadow'], tab['letter-spacing']], ['400', '1px 0', '1px'], 'bold the Windows 98 way, each letter drawn twice');
    assert.ok(parseFloat(tab['min-height']) * 16 >= 44, 'a tab is 44px tall, so nobody misses it');
  }
  assert.match(js, /\[role="tab"\]/, 'tapping a tab swaps the note');
});

test('HB-355: each note ends with its profile song and no join button, and the name under the text is gone', () => {
  for (const who of ['john', 'mj']) {
    const p = panel(`letter-${who}`);
    assert.match(p.slice(p.indexOf('class="byline"')), /<button class="drawn song" type="button" aria-pressed="false"[^>]*><img src="img\/song\.svg"[^>]* alt="my profile song">/, `${who}'s song`);
    assert.doesNotMatch(p, /button-main|img\/join-|href="#email"/, `${who}'s letter has no join button`);
  }
  assert.doesNotMatch(css, /\.song\{[^}]*margin-left:auto/, 'the song starts at the left under the name, never alone at the far right');
  assert.doesNotMatch(note, /class="signature"/, 'the extra "john" under the note is gone');
});

test('HB-355: mj\'s note is his own words, his blue photo and his song', () => {
  const p = panel('letter-mj');
  for (const words of ['yurrrrrr', 'when its 3AM', 'she will never judge you for being you', 'help ur homeboy out', 'mj, co-founder']) assert.ok(p.includes(words), words);
  assert.match(p, /src="img\/mj\.jpg"/);
  assert.match(p, /spotify:track:0TlLq3lA83rQOYtrqBqSct/, 'Drake, Nonstop');
});

test('HB-355: the top-right folder now opens mj\'s mirror photo, cropped at the shoulders', () => {
  assert.match(html, /aria-label="mj\.jpg, tap to open"/);
  assert.match(html, /src="img\/mj-mirror\.webp"/);
  assert.doesNotMatch(html, /img\/meetup\.webp/);
});

test('HB-356: switching notes never changes the page height or drops the playing song: both notes share one spot and the hidden one is only made invisible', () => {
  assert.match(note, /<div class="note-pages">\s*<div class="window-body" id="letter-john"/, 'both notes sit in one box');
  assert.match(css, /\.note-pages\{display:grid;grid-template-columns:minmax\(0,1fr\)\}/);
  assert.match(css, /\.note-pages>\[role="tabpanel"\]\{grid-area:1\/1\}/, 'stacked in the same cell, so the box is as tall as the longer note');
  assert.match(css, /\[role="tabpanel"\]\{display:flex;flex-direction:column;/, 'a note is laid out even while hidden, so its song player is never torn down');
  assert.match(css, /\[role="tabpanel"\]\[hidden\]\{visibility:hidden\}/);
});
