import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, sections } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

const hero = sections().find((s) => s.cls === 'hero')?.html ?? '';
const copy = hero.match(/<div class="hero-copy">([\s\S]*?)<\/div>\s*<div class="stage">/)?.[1] ?? '';
const stage = hero.match(/<div class="stage">([\s\S]*?)<\/div>\s*<div class="capsule">/)?.[1] ?? '';
const text = (s) => s.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();

test('John 2026-12-23: the first screen still asks right away: an upright sans headline, one line that says what Belfy is, the email field, his drawn join button and see how it works', () => {
  assert.match(copy, /<h1 id="hero-title">a floating robot seal that keeps you company<\/h1>/);
  assert.equal(copy.match(/<p class="lede">/g)?.length, 1, 'one value line, its words are checked in cozy-pitch');
  assert.match(html, /<meta name="description" content="On bad days, your friends can still reach you\. Belfy will float around your home to cheer you up\. When a friend sends a digital fish by phone, your Belfy will float over to say hi\. We're building her\. We'll email when she can float\.">/, 'John 2026-12-27: the Google line is the welcome sentence');
  assert.match(copy, /<input id="email" name="email" type="email"[^>]*required>/);
  assert.match(copy, /<button class="drawn" type="submit"><img src="img\/join-round\.svg" width="\d+" height="\d+" alt="join the waitlist"><\/button>/);
  assert.match(copy, /<a class="see-how" href="#fix">see how it works<\/a>/);
  assert.ok(copy.indexOf('<h1') < copy.indexOf('<form'), 'the form follows the headline');
});

test('John 2026-12-23: Belfy is the live demo under the words: a bubble button she lives in, and she never talks, so her mood is only read out by screen readers', () => {
  assert.ok(stage, 'a .stage next to the copy');
  assert.match(stage, /<\/button>\s*<p class="sr status" role="status">mood: <strong class="mood">happy<\/strong><\/p>/);
  assert.match(stage, /<button class="win-logo" type="button" aria-label="Belfy the seal in her bubble: hover, press and hold, or press Enter to poke her">/);
  assert.match(stage, /<span class="logo-body">\s*<svg/);
  assert.doesNotMatch(stage, /Concept|building her in public|class="caption"/, 'John took the concept line out of her window');
});

test('John 2026-12-27: her bubble is the round line he drew, so the button is round too and keeps the shape of his drawing, with no box behind it, never a square frame and never cut off', () => {
  const body = declared('.logo-body');
  for (const box of ['background', 'border', 'box-shadow', 'overflow', 'backdrop-filter']) assert.equal(body[box], undefined, `no ${box} around the drawing`);
  const btn = declared('.win-logo');
  const corners = btn['border-radius'].match(/[\d.]+(?=%)/g).map(Number);
  assert.ok(corners.length > 0 && corners.every((corner) => corner >= 40), `a round button, so the focus ring hugs her, not ${btn['border-radius']}`);
  const [, , wide, tall] = stage.match(/<svg [^>]*viewBox="([^"]+)"/)[1].split(' ').map(Number);
  assert.equal(btn['aspect-ratio'], `${wide}/${tall}`, 'the button keeps the shape of his drawing, so she is never squashed and nothing jumps');
});

test('the bubble button is a real button with a name, a visible focus ring that holds 3 to 1 on the sea blue, and a 44px target', () => {
  assert.match(html, /<button class="win-logo" type="button" aria-label=/);
  const ring = declared('.win-logo:focus-visible');
  assert.equal(ring.outline, '3px solid var(--ink)', 'an ink line outside a white band, so some part of the ring holds 3 to 1 on every face it crosses');
  assert.equal(declared('.win-logo')['min-width'], '2.75rem', 'a 44px target');
});

test('John 2026-12-23: the hero is calmer, it keeps six desk pieces: the time machine and the five photo folders', () => {
  const tokens = [...hero.matchAll(/\sclass="([^"]*)"/g)].flatMap((m) => m[1].split(/\s+/));
  const count = (name) => tokens.filter((t) => t === name).length;
  assert.deepEqual([count('time-machine'), count('toy-folder'), count('toy'), count('mountain')], [1, 5, 5, 0]);
  assert.equal(declared('.capsule')['pointer-events'], 'none');
});

test('the old stock lines are gone and the copy is John\'s words', () => {
  assert.doesNotMatch(text(html), /Pick what matters to you/);
  assert.doesNotMatch(text(html).replace('see how it works', ''), /how it works/i, 'John 2026-12-27 said yes to it on the link to the comic, and only there');
});

test('the headline is big and balanced: 46px on a laptop, 40px or a bit less on a phone, and never one orphan word', () => {
  const size = (rem) => parseFloat(declaredAt('h1', rem)['font-size']) * 16;
  assert.equal(size(60), 40);
  assert.equal(parseFloat(declaredAt('.hero-copy h1', 90)['font-size']) * 16, 46);
  assert.equal(declaredAt('.hero-copy h1', 23.4)['font-size'], 'min(2.5rem,calc((100vw - 4rem) / 9.75))');
  assert.equal(declared('h1')['text-wrap'], 'balance');
});

test('the phone footnote uses the full width the hero gives it', () => {
  assert.equal(declaredAt('.hero .privacy', 23.4)['padding-inline'], undefined, 'the footnote adds no side padding of its own: the hero already keeps it 20px clear of the screen edge, and 20px more would push the longer line to five lines');
});

test('HB-337, John 2026-12-27, only normal and bold: the day the time machine remembers reads at the small print size in the page font, never shrunk to fit', () => {
  const d = declared('.capsule-line');
  assert.deepEqual([d['font-family'], d['font-size'], d['font-weight']], [undefined, '.875rem', '400']);
});

test('right under the join pills the Google button (John 2026-12-26) and, John 2026-12-27, a strip that says made by john, mj & ritojit, college students, with three 40px round faces that opens the notes, sits above the page, and a message takes the Google spot', () => {
  assert.match(copy, /<p class="form-note" id="note-hero" role="status" aria-live="polite"><\/p>\s*<div class="extras">\s*<a class="google"[^\n]*<\/a>\s*<\/div>/);
  assert.match(hero, /<p class="made-by"><a href="#founder"><img class="founder-photo" src="img\/john-mirror\.jpg" alt="" width="40" height="40" decoding="async"><img class="founder-photo" src="img\/mj\.jpg" alt="" width="40" height="40" decoding="async"><img class="founder-photo" src="img\/ritojit\.jpg" alt="" width="40" height="40" decoding="async">made by john, mj &amp; ritojit, college students<\/a><\/p>/);
  const photo = declared('.made-by .founder-photo');
  assert.deepEqual([photo.width, photo.height], ['var(--face)', 'var(--face)'], 'round faces, as tall as they are wide');
  assert.equal(declared('.founder-photo')['border-radius'], '50%', 'round like the note avatar');
  assert.equal(declared('.hero .form-note:empty').position, 'absolute', 'an empty message slot hands its room to the Google button');
  assert.equal(declared('.extras')['min-height'], declared('.hero :is(.form-note,.capsule-line):not(:empty)')['min-height'], 'a message is as tall as the line it takes');
  assert.match(css, /\n\.form-note:not\(:empty\):not\(\[data-state=error\]\)\+\.extras\{display:none\}\n/, 'a message takes the Google spot, and Google stays for a second try after an error');
});

test('the browser tab and share title say the same thing as the big top line', () => {
  const h1 = copy.match(/<h1 id="hero-title">([^<]+)<\/h1>/)[1];
  assert.equal(html.match(/<title>([^<]+)<\/title>/)[1], `HeyBelfy: ${h1}`);
  assert.equal(html.match(/<meta property="og:title" content="([^"]+)">/)[1], `HeyBelfy: ${h1}`);
});
