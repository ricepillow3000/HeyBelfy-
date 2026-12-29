import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { declared, declaredAt } from './css.mjs';

const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const css = readFileSync(new URL('../style.css', import.meta.url), 'utf8');
const note = html.match(/<section class="note"[\s\S]*?<\/section>/)?.[0] ?? '';

test('John 2026-12-23: the notes are one centred window with a plain name and no big heading, and the ask comes right after them, last before the footer', () => {
  assert.match(note, /^<section class="note" id="founder" aria-label="notes from john, mj and ritojit">/);
  assert.match(note, /<span class="window-name">notes<\/span>/, 'a small plain label in the title bar, nothing else');
  const ask = note.indexOf('<div class="tile tile-ask');
  assert.ok(ask > note.indexOf('class="window win-founder'), 'the ask follows the notes');
  assert.doesNotMatch(note.slice(0, ask), /<h[1-6]/, 'no heading above or inside it: the window is the note');
  assert.match(html, /<\/section>\s*<\/main>\s*<footer/, 'and nothing comes between the ask and the footer');
  assert.ok(html.indexOf('id="alarm"') < html.indexOf('id="founder"') && html.indexOf('id="founder"') < html.indexOf('<footer'));
  assert.equal((note.match(/class="window win-founder/g) || []).length, 1);
});

test("the note says what John wrote, in his casual voice, in plain words: no bold lead-ins, no highlighter", () => {
  for (const line of ['hi,', 'she can&#39;t fold your laundry or walk your dog', 'she&#39;d never say it out loud, but she&#39;s totally rooting for you.', 'making physical AI cute, for millions of people to use', 'as long as we keep going, we&#39;re still in the game.', '(not that i&#39;m getting sentimental or anything.)', 'join the waitlist &amp; lmk what you think! :)']) assert.ok(note.includes(line), `the note should say: ${line}`);
  assert.doesNotMatch(note, /<strong>(?!john, founder|(?:mj|ritojit), co-founder)|<mark|<b>/, 'nothing bold and nothing highlighted inside the letter');
  assert.doesNotMatch(note, /==/);
  assert.doesNotMatch(note, /—/, 'no em dashes');
});

test('the bottom of the window: John\'s round avatar, "john, founder" with his GitHub, and no extra name under the note', () => {
  assert.match(note, /<img class="founder-photo" src="img\/john-mirror\.jpg" alt="" width="48" height="48"/);
  assert.match(css, /\.founder-photo\{[^}]*width:3rem;height:3rem;border-radius:50%/, 'a small round avatar');
  assert.match(note, /<a class="founder" href="https:\/\/github\.com\/ricepillow3000" target="_blank" rel="noopener" aria-label="john, founder, on GitHub \(opens in a new tab\)">/);
  assert.match(note, /<strong>john, founder<\/strong>/);
  assert.doesNotMatch(note, /class="signature"/, 'no extra name under the note');
  assert.ok(note.indexOf('class="letter"') < note.indexOf('class="byline"'), 'the byline is at the bottom');
  const size = statSync(new URL('../img/john-mirror.jpg', import.meta.url)).size;
  assert.ok(size > 2000 && size < 40000, `john-mirror.jpg is ${size} bytes`);
});

test('the note window is the whole content column and its letter is about 640px wide, one column, with a comfortable line height, and does not animate on its own', () => {
  assert.match(css, /\.win-founder\{width:auto;max-width:45rem;margin:0 auto;border:0\}/, 'the window is 720px, centred, and the letter fills it');
  assert.match(css, /\.letter\{[^}]*line-height:round\(1\.65em,1px\)/);
  assert.doesNotMatch(css, /\.letter-grid|\.note-side|\.doodles/, 'no side column');
  assert.doesNotMatch(css, /\.win-founder\{[^}]*animation/);
});

test('John 2026-12-27, only normal and bold: the letter reads in dark ink at normal weight and 16px on every screen, never thin or grey', () => {
  for (const rem of [20, 23.4, 48, 60, 80, 90]) {
    const letter = declaredAt('.letter', rem);
    assert.deepEqual([letter['font-weight'], letter['font-size'], letter.color, letter.opacity], ['400', '1rem', undefined, undefined], `letter at ${rem}rem`);
  }
  assert.equal(declared('.window-body').color ?? declared('body').color, 'var(--words)', 'ink in light mode, cream in the dark');
});

test('the footnote line wraps in balanced lines', () => {
  assert.match(css, /\.lede,\.caption,\.privacy,\.foot p\{text-wrap:balance\}/);
});
