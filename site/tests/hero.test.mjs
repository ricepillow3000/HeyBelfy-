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
  assert.match(html, /<meta name="description" content="She'll say hi when you get home\. When a friend is thinking of you, they can send her a fish from their phone, and she'll float over to check on you\. We're still building her\. Join and we'll email you when she's out\.">/, 'John 2026-12-27: the Google line is the welcome sentence');
  assert.match(copy, /<input id="email" name="email" type="email"[^>]*required>/);
  assert.match(copy, /<button class="drawn" type="submit"><img src="img\/join-round\.svg" width="\d+" height="\d+" alt="join the waitlist"><\/button>/);
  assert.match(copy, /<a class="see-how" href="#fix">see how it works<\/a>/);
  assert.ok(copy.indexOf('<h1') < copy.indexOf('<form'), 'the form follows the headline');
});

test('the hero is centred like a poster: headline, lede, field and pills in the middle column, with no left text and right picture split, at every width', () => {
  for (const rem of [23.4, 48, 90]) {
    const hero = declaredAt('.hero', rem);
    assert.equal(hero['text-align'], 'center', `${rem}rem`);
    assert.deepEqual([hero.display, hero['flex-direction'], hero['align-items'], hero['justify-items']], ['grid', 'column', 'center', 'center'], `${rem}rem: the exact layout`);
    assert.equal(hero['grid-template-columns'], 'minmax(0,1fr) auto minmax(0,1fr)', `${rem}rem: the middle column holds Belfy, the side columns hold the two props`);
    assert.equal(declaredAt('.waitlist', rem).margin, '0 auto');
    assert.equal(declaredAt('.join-row', rem)['justify-content'], 'center');
  }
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
  assert.match(declaredAt('.stage', 90)['grid-template-columns'] ?? declaredAt('.hero', 90)['grid-template-columns'] ?? '', /\S/, 'two columns on a laptop');
});

test('the bubble button is a real button with a name, a visible focus ring that holds 3 to 1 on the sea blue, and a 44px target', () => {
  assert.match(html, /<button class="win-logo" type="button" aria-label=/);
  const ring = declared('.win-logo:focus-visible');
  assert.equal(ring.outline, '3px solid var(--ink)', 'an ink line outside a white band, so some part of the ring holds 3 to 1 on every face it crosses');
  assert.equal(declared('.win-logo')['min-width'], '2.75rem', 'a 44px target');
});

test('on a phone the bubble sits between the lede and the form, so her face is on the first screen', () => {
  const small = (sel) => declaredAt(sel, 23.4);
  assert.equal(small('.hero').display, 'grid');
  assert.equal(small('.hero-copy').display, 'contents');
  const order = (sel) => Number(small(sel).order);
  assert.ok(order('.hero-copy h1') < order('.stage'), 'headline first');
  assert.ok(order('.hero-copy .lede') < order('.stage'));
  assert.ok(order('.stage') < order('.hero-copy .waitlist'), 'the form follows her');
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

test('the headline is big and balanced: 80px on a wide laptop, 48px on a phone and never one orphan word', () => {
  const size = (rem) => parseFloat(declaredAt('h1', rem)['font-size']) * 16;
  assert.equal(declaredAt('h1', 90)['font-size'], 'var(--f)', 'on a laptop it grows with the width and the height, from 64px to 112px, 96px on a 1440 by 900 screen');
  assert.ok(size(23.4) >= 36 && size(23.4) <= 48, `${size(23.4)}px on a phone`);
  assert.equal(declared('h1')['text-wrap'], 'balance');
});

test('John 2026-12-23: on a laptop the time machine stands level with Belfy, on its own now that the matterhorn moved', () => {
  assert.equal(declaredAt('.capsule', 90)['--my'], 'calc(var(--belfy) - 5rem)');
  assert.equal(declaredAt('.time-machine', 90).height, '5rem');
});

test('the phone footnote uses the full width the hero gives it', () => {
  assert.equal(declaredAt('.hero .privacy', 23.4)['padding-inline'], undefined, 'the footnote adds no side padding of its own: the hero already keeps it 20px clear of the screen edge, and 20px more would push the longer line to five lines');
});

test('HB-337, John 2026-12-27, only normal and bold: the day the time machine remembers reads at the small print size in the page font, never shrunk to fit', () => {
  const d = declared('.capsule-line');
  assert.deepEqual([d['font-family'], d['font-size'], d['font-weight']], [undefined, '.875rem', '400']);
});

test('right under the join pills the Google button (John 2026-12-26) and, John 2026-12-27, a strip that says made by john & mj, college students, with two 40px round faces that opens the notes, it sits in the empty message slot so the page is no taller, and a message takes its place', () => {
  assert.match(copy, /<p class="form-note" id="note-hero" role="status" aria-live="polite"><\/p>\s*<div class="extras">\s*<a class="google"[^\n]*<\/a>\s*<p class="made-by"><a href="#founder"><img class="founder-photo" src="img\/john-mirror\.jpg" alt="" width="40" height="40" decoding="async"><img class="founder-photo" src="img\/mj\.jpg" alt="" width="40" height="40" decoding="async">made by john &amp; mj, college students<\/a><\/p>/);
  const photo = declared('.made-by .founder-photo');
  assert.deepEqual([photo.width, photo.height], ['2.5rem', '2.5rem'], '40px faces, big enough to see');
  assert.equal(declared('.founder-photo')['border-radius'], '50%', 'round like the note avatar');
  assert.equal(declared('.hero .form-note:empty').position, 'absolute', 'an empty message slot hands its room to the strip');
  for (const rem of [23.4, 60, 90]) {
    const strip = { ...declaredAt('.extras', rem), ...declaredAt('.hero .extras', rem) };
    const slot = declaredAt('.hero .form-note', rem);
    for (const prop of ['min-height', 'order', 'margin-top']) assert.equal(strip[prop], slot[prop], `${rem}rem: the strip has the slot's ${prop}`);
  }
  assert.match(css, /\n  :where\(\[data-phone=tall\]\) \.hero \.form-note\{order:0\}\n  :where\(\[data-phone=tall\]\) \.hero \.extras\{order:0;align-content:flex-start\}\n/, 'on a tall phone it moves up with the slot');
  assert.match(css, /\n\.form-note:not\(:empty\)\+\.extras\{display:none\}\n/, 'a message takes its place');
});

test('the hero reserves the full height of its join message so nothing moves when it shows: one line and 20px of padding on a laptop, the Google button over the made by line on a phone, held by the last grid row so the box itself hugs its words', () => {
  assert.equal(declaredAt('.hero .form-note', 90)['min-height'], '2.75rem');
  const strip = [declared('.google')['min-height'], declared(':where([data-phone=tall]) .hero .made-by')['margin-top'], declared('.made-by a')['min-height']];
  assert.deepEqual(strip, ['2.75rem', '.25rem', '2.75rem']);
  const tall = `${strip.reduce((sum, v) => sum + parseFloat(v), 0)}rem`;
  assert.equal(declaredAt('.hero .waitlist', 23.4)['grid-template-rows'], `auto auto minmax(${tall},auto)`, 'the phone row is as tall as the strip a message replaces');
  assert.equal(declared(':where([data-phone=tall]) .hero .waitlist')['grid-template-rows'], `auto minmax(${tall},auto) minmax(4.25rem,auto)`, 'on a tall phone the message moves up a row, so that row keeps the height');
  assert.equal(declaredAt('.hero .form-note', 23.4)['min-height'], tall);
  const shown = declared('.form-note[data-state=ok]');
  assert.deepEqual([shown.padding, shown['line-height'], shown['text-wrap']], ['.625rem .75rem', '1.5rem', 'balance']);
});

test('on a short screen the globe shrinks with the height so the join pills stay on the first screen', () => {
  assert.match(css, /@media \(min-width:48rem\) and \(max-height:60rem\)\{\n  \.win-logo\{width:clamp\(9rem,calc\(100svh - 44rem\),19rem\)\}\n/);
});

test('the browser tab and share title say the same thing as the big top line', () => {
  const h1 = copy.match(/<h1 id="hero-title">([^<]+)<\/h1>/)[1];
  assert.equal(html.match(/<title>([^<]+)<\/title>/)[1], `HeyBelfy: ${h1}`);
  assert.equal(html.match(/<meta property="og:title" content="([^"]+)">/)[1], `HeyBelfy: ${h1}`);
});
