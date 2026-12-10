import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, statSync } from 'node:fs';

const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const css = readFileSync(new URL('../style.css', import.meta.url), 'utf8');
const note = html.match(/<section id="founder"[\s\S]*?<\/section>/)?.[0] ?? '';

test('a founder note window sits right before the waitlist', () => {
  assert.ok(note, 'add <section id="founder" class="window win-founder"> with the note');
  assert.match(note, /class="window win-founder"/);
  assert.match(note, /<span class="window-name">notes-from-john\.txt<\/span>/, 'a retro notes window title');
  assert.ok(html.indexOf('id="build"') < html.indexOf('id="founder"') && html.indexOf('id="founder"') < html.indexOf('id="join"'), 'put the note after build-log and before join.app, so "join the waitlist" comes right after it');
});

test("the note says what John approved, in his casual voice", () => {
  for (const line of [
    'hi friend,',
    'she can&#39;t fold your laundry or walk your dog',
    'she&#39;d never say it out loud, but she&#39;s totally rooting for you.',
    'making physical AI cute, for millions of people to use',
    '<mark>as long as we keep going, we&#39;re still in the game.</mark>',
    '(not that i&#39;m getting sentimental or anything.)',
    'join the waitlist &amp; lmk what you think! :)',
  ]) assert.ok(note.includes(line), `the note should say: ${line}`);
  assert.doesNotMatch(note, /==/, 'no double equal signs, the highlight is a <mark>');
  assert.doesNotMatch(note, /—/, 'no em dashes');
});

test('signed by John with his photo, "founder" and his GitHub', () => {
  assert.match(note, /<img class="founder-photo" src="img\/john\.jpg" alt="" width="64" height="64"/, 'square photo with a fixed size; alt is empty because his name sits right next to it');
  assert.match(css, /\.founder-photo\{[^}]*width:4rem;height:4rem/, 'the photo stays square on the page');
  assert.match(note, /<a class="founder" href="https:\/\/github\.com\/ricepillow3000" aria-label="john, founder, on GitHub">/, 'the link says once who it is and where it goes');
  assert.match(note, /<strong>john<\/strong>\s*<span>founder<\/span>/);
  const size = statSync(new URL('../img/john.jpg', import.meta.url)).size;
  assert.ok(size > 2000 && size < 40000, `john.jpg should be a small cropped photo, it is ${size} bytes`);
});

test('the highlighter and the reveal follow the house rules', () => {
  assert.match(css, /\.letter mark\{[^}]*background:color-mix\(in srgb,var\(--pink\) \d+%,var\(--white\)\)/, 'highlight in Belfy pink, not a new color');
  assert.match(css, /\.founder-photo\{[^}]*box-shadow:inset/, 'photo sits in a sunken Win98 frame');
  assert.match(css, /\.founder span\{[^}]*color:color-mix\(in srgb,var\(--ink\) (7\d|8\d)%,var\(--white\)\)/, 'the grey founder label stays dark enough to read (4.5 to 1)');
  assert.doesNotMatch(css, /\.win-founder\{[^}]*animation/, 'the shared window fade already reveals the note, a second rule would never run');
});
