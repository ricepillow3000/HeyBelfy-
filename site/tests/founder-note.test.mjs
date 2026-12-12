import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';
import { declared } from './css.mjs';

const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const css = readFileSync(new URL('../style.css', import.meta.url), 'utf8');
const note = html.match(/<section class="note"[\s\S]*?<\/section>/)?.[0] ?? '';

test('the note is one centred window in its own section, right before the waitlist, with a plain name and no big heading above it', () => {
  assert.match(note, /^<section class="note" id="founder" aria-label="a note from john">/);
  assert.match(note, /<span class="window-name">notes<\/span>/, 'a small plain label in the title bar, nothing else');
  assert.doesNotMatch(note, /<h[1-6]/, 'no heading above or inside it: the window is the note');
  assert.ok(html.indexOf('id="alarm"') < html.indexOf('id="founder"') && html.indexOf('id="founder"') < html.indexOf('id="join"'));
  assert.equal((note.match(/class="window win-founder/g) || []).length, 1);
});

test("the note says what John wrote, in his casual voice, in plain words: no bold lead-ins, no highlighter", () => {
  for (const line of ['hi friend,', 'she can&#39;t fold your laundry or walk your dog', 'she&#39;d never say it out loud, but she&#39;s totally rooting for you.', 'making physical AI cute, for millions of people to use', 'as long as we keep going, we&#39;re still in the game.', '(not that i&#39;m getting sentimental or anything.)', 'join the waitlist &amp; lmk what you think! :)']) assert.ok(note.includes(line), `the note should say: ${line}`);
  assert.doesNotMatch(note, /<strong>(?!john, founder)|<mark|<b>/, 'nothing bold and nothing highlighted inside the letter');
  assert.doesNotMatch(note, /==/);
  assert.doesNotMatch(note, /—/, 'no em dashes');
});

test('the bottom of the window: John\'s round avatar, "john, founder" with his GitHub, and his signature in Geist Mono', () => {
  assert.match(note, /<img class="founder-photo" src="img\/john\.jpg" alt="" width="48" height="48"/);
  assert.match(css, /\.founder-photo\{[^}]*width:3rem;height:3rem;border-radius:50%/, 'a small round avatar');
  assert.match(note, /<a class="founder" href="https:\/\/github\.com\/ricepillow3000" target="_blank" rel="noopener" aria-label="john, founder, on GitHub \(opens in a new tab\)">/);
  assert.match(note, /<strong>john, founder<\/strong>/);
  assert.match(note, /<p class="signature">john <span class="aside">\(current favorite word: matterhorn\)<\/span><\/p>/);
  assert.match(css, /\.signature\{[^}]*font-family:var\(--mono\)/, 'the signature is in Geist Mono');
  assert.ok(note.indexOf('class="letter"') < note.indexOf('class="byline"'), 'the byline is at the bottom');
  const size = statSync(new URL('../img/john.jpg', import.meta.url)).size;
  assert.ok(size > 2000 && size < 40000, `john.jpg is ${size} bytes`);
});

test('the note window is the whole content column and its letter is about 640px wide, one column, with a comfortable line height, and does not animate on its own', () => {
  assert.match(css, /\.win-founder\{max-width:45rem;margin:0 auto\}/, 'the window is 720px, centred, and the letter fills it');
  assert.match(css, /\.letter\{[^}]*line-height:round\(1\.65em,1px\)/);
  assert.doesNotMatch(css, /\.letter-grid|\.note-side|\.doodles/, 'no side column');
  assert.doesNotMatch(css, /\.win-founder\{[^}]*animation/);
});

test('the letter reads in dark ink at a firm weight, never thin or grey', () => {
  const letter = declared('.letter');
  assert.equal(letter['font-weight'], '500', 'a firm 500 weight so the scanlines never thin it out');
  assert.equal(declared('.window-body').color ?? declared('body').color, 'var(--ink)', 'the dark ink colour');
});

test('on a phone the aside of the signature sits on its own line, with John\'s words untouched, and the footnote line wraps in balanced lines', async () => {
  const { declaredAt } = await import('./css.mjs');
  const aside = declaredAt('.signature .aside', 23.4);
  assert.deepEqual([aside.display, aside['font-size'], aside['white-space']], [undefined, '.875rem', undefined], 'the aside stays inline with john, in 14px mono, never smaller');
  assert.match(css, /\.lede,\.caption,\.tile-copy p,\.privacy,\.pixel-note,\.signature,\.foot p\{text-wrap:balance\}/);
});

test('the signature stays in the text column: it never gets a negative side margin that pushes it left of the avatar', async () => {
  const { declaredAt } = await import('./css.mjs');
  for (const rem of [23.4, 48, 90]) {
    const s = declaredAt('.signature', rem);
    assert.equal(s['margin-inline'], undefined, `${rem}rem`);
    assert.equal(s.margin, '.5rem 0 0', `${rem}rem`);
  }
});
