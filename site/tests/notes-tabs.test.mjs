import test from 'node:test';
import assert from 'node:assert/strict';
import { css, html, js } from './source.mjs';

const note = html.slice(html.indexOf('<section class="note"'), html.indexOf('</section>', html.indexOf('<section class="note"')));
const panel = (id) => { const from = note.indexOf(`id="${id}"`); const next = note.indexOf('role="tabpanel"', note.indexOf('role="tabpanel"', from) + 1); return note.slice(from, next === -1 ? note.length : next); };

test('HB-355: the notes window has two big tabs like an old file browser, john first and mj second', () => {
  const tabs = [...note.matchAll(/<button class="bevel note-tab" type="button" role="tab" id="tab-(\w+)" aria-controls="letter-(\w+)" aria-selected="(true|false)"/g)].map((m) => [m[1], m[2], m[3]]);
  assert.deepEqual(tabs, [['john', 'john', 'true'], ['mj', 'mj', 'false']], 'two tabs in a role="tablist": john open, mj next');
  assert.match(note, /role="tablist"/);
  assert.match(note, /id="letter-mj" role="tabpanel" aria-labelledby="tab-mj" hidden/, 'mj\'s note waits hidden until his tab is picked');
  assert.match(css, /\.note-tab\{[^}]*font-size:(1\.[2-9]|[2-9])/, 'the tabs are big enough that nobody misses them');
  assert.match(js, /\[role="tab"\]/, 'tapping a tab swaps the note');
});

test('HB-355: each note ends with the join button right next to its profile song, and the name under the text is gone', () => {
  for (const who of ['john', 'mj']) {
    const p = panel(`letter-${who}`);
    const byline = p.slice(p.indexOf('class="byline"'));
    assert.match(byline, /class="glossy song"[\s\S]*class="glossy button button-main" href="#email"/, `${who}'s join button sits by the song`);
    assert.doesNotMatch(p.slice(0, p.indexOf('class="byline"')), /button-main/, `${who}'s letter no longer ends in its own join button`);
  }
  assert.doesNotMatch(note, /class="signature"/, 'the extra "john" under the note is gone');
});

test('HB-355: mj\'s note is his own words, his blue photo and his song', () => {
  const p = panel('letter-mj');
  for (const words of ['yurrrrrr', 'when its 3AM', 'she will never judge you for being you', 'help ur homeboy out', 'mj, co-founder']) assert.ok(p.includes(words), words);
  assert.match(p, /src="img\/mj\.jpg"/);
  assert.match(p, /spotify:track:0TlLq3lA83rQOYtrqBqSct/, 'Drake, Nonstop');
});

test('HB-355: the top-right folder now opens mj\'s mirror photo, cropped at the shoulders', () => {
  assert.match(html, /aria-label="Folder: mj\.jpg, tap to open"/);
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
