import { test } from 'node:test';
import assert from 'node:assert/strict';
import { blocks, html, css, sections } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
const hero = sections().find((s) => s.cls === 'hero')?.html ?? '';
const copy = hero.match(/<div class="hero-copy">([\s\S]*?)<\/div>\s*<div class="stage">/)?.[1] ?? '';
const stage = hero.match(/<div class="stage">([\s\S]*?)<\/div>\s*<div class="pals l">/)?.[1] ?? '';
const text = (s) => s.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();

test('John 2026-12-23: the first screen still asks right away: an upright sans headline, one line that says what Belfy is, the email field, the join pill and see the alarm', () => {
  assert.match(copy, /<h1 id="hero-title">a floating companion, not a chatbot<\/h1>/);
  assert.equal(copy.match(/<p class="lede">/g)?.length, 1, 'one value line, its words are checked in cozy-pitch');
  assert.match(html, /<meta name="description" content="A tiny seal who'll cheer you on and hum back when you say hi. She's not out yet, so join the list and you'll hear first.">/, 'HB-94: the Google line is the share line');
  assert.match(copy, /<input id="email" name="email" type="email"[^>]*required>/);
  assert.match(copy, /<button class="glossy button button-main" type="submit"><i class="pill-shine" aria-hidden="true"><\/i>join the waitlist<\/button>/);
  assert.match(copy, /<a class="see-alarm" href="#alarm">see the alarm<\/a>/);
  assert.ok(copy.indexOf('<h1') < copy.indexOf('<form'), 'the form follows the headline');
});

test('the hero is centred like a poster: headline, lede, field and pills in the middle column, with no left text and right picture split, at every width', () => {
  for (const rem of [23.4, 48, 90]) {
    const hero = declaredAt('.hero', rem);
    assert.equal(hero['text-align'], 'center', `${rem}rem`);
    assert.deepEqual([hero.display, hero['justify-items']], ['grid', 'center'], `${rem}rem: the exact layout`);
    assert.equal(hero['grid-template-columns'], 'minmax(0,1fr) auto minmax(0,1fr)', `${rem}rem: the middle column holds Belfy, the side columns hold her pals`);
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

test('John 2026-12-25: her bubble is glass, so it is round with a thin soft blue rim, not a thick indigo ring, and never a square frame', () => {
  const body = declared('.logo-body');
  assert.equal(body['border-radius'], '50%');
  assert.equal(body.background, undefined, 'the square indigo plate is gone');
  const btn = declared('.win-logo');
  assert.equal(btn['border-radius'], '50%');
  assert.equal(btn['box-shadow'], '0 0 0 2px var(--edge)', 'a thin rim');
  assert.equal(btn['aspect-ratio'], '1');
});

test('the bubble button is a real button with a name, a visible focus ring that holds 3 to 1 on the sea blue, and a 44px target', () => {
  assert.match(html, /<button class="win-logo" type="button" aria-label=/);
  const ring = declared('.win-logo:focus-visible');
  assert.equal(ring.outline, '3px solid var(--ink)', 'an ink line outside a white band, so some part of the ring holds 3 to 1 on every face it crosses');
  const smallest = [...css.matchAll(/--belfy:(?:clamp\()?([\d.]+)rem/g)].map((m) => +m[1]);
  assert.ok(smallest.length >= 4 && smallest.every((n) => n >= 2.75), `a 44px target at every size: ${smallest}`);
});

test('on a phone the bubble sits between the lede and the form, so her face is on the first screen', () => {
  const small = (sel) => declaredAt(sel, 23.4);
  assert.equal(small('.hero').display, 'grid');
  assert.equal(small('.hero-copy').display, 'contents');
  const order = (sel) => parseInt(small(sel)['grid-area'], 10);
  assert.ok(order('.hero-copy h1') < order('.stage'), 'headline first');
  assert.ok(order('.hero-copy .lede') < order('.stage'));
  assert.ok(order('.stage') < order('.hero-copy .waitlist'), 'the form follows her');
});

test('John 2026-12-25: the hero keeps six desk pieces: the time machine, the matterhorn and the four photo folders', () => {
  const tokens = [...hero.matchAll(/\sclass="([^"]*)"/g)].flatMap((m) => m[1].split(/\s+/));
  const count = (name) => tokens.filter((t) => t === name).length;
  assert.deepEqual([count('time-machine'), count('toy-folder'), count('toy'), count('mountain')], [1, 4, 4, 1]);
});

test('the old stock lines are gone and the copy is John\'s words', () => {
  assert.doesNotMatch(text(html), /Pick what matters to you/);
  assert.doesNotMatch(text(html), /how it works/i);
});

test('the headline is big and balanced: up to 72px on a laptop, 40px on a phone and never one orphan word', () => {
  const size = (rem) => parseFloat(declaredAt('h1', rem)['font-size']) * 16;
  assert.equal(declared('.hero-copy h1', desk)['font-size'], 'clamp(2.75rem,7.2svh,4.5rem)', 'on a laptop it grows with the height, from 44px to 72px');
  assert.ok(size(23.4) >= 36 && size(23.4) <= 48, `${size(23.4)}px on a phone`);
  assert.equal(declared('h1')['text-wrap'], 'balance');
});

test('John 2026-12-25: from a tablet up the time machine and the matterhorn stand level with each other, one on each side of Belfy, with the seal photos outside them', () => {
  for (const rem of [48, 60, 90]) {
    assert.equal(declaredAt('.pals :is(.mountain,.time-machine)', rem)['grid-area'], '1/2/3', 'both take the middle of the row');
    assert.equal(declaredAt('.pals', rem)['align-items'], 'center');
    assert.equal(declaredAt('.pals.r .time-machine', rem)['grid-column'], '1', 'the side next to her');
    assert.equal(declaredAt('.pals.r .gif', rem)['grid-column'], '2');
  }
});

test('the phone footnote uses the full width the hero gives it', () => {
  assert.equal(declaredAt('.hero .privacy', 23.4)['padding-inline'], undefined, 'the footnote adds no side padding of its own: the hero already keeps it 20px clear of the screen edge, and 20px more would push the longer line to five lines');
});

test('HB-337, John 2026-12-23: the day the time machine remembers reads at the small print size in Geist Mono, never shrunk to fit', () => {
  const d = declared('.capsule-line');
  assert.deepEqual([d['font-family'], d['font-size'], d['font-weight']], ['var(--mono)', '.875rem', '500']);
});

test('right under the join pills a small strip says made by john & mj with two tiny round photos, it sits in the empty message slot so the page is no taller, and a message takes its place', () => {
  assert.match(copy, /<p class="form-note" id="note-hero" role="status" aria-live="polite"><\/p>\s*<p class="made-by"><img class="founder-photo" src="img\/john\.jpg" alt="" width="24" height="24" decoding="async"><img class="founder-photo" src="img\/mj\.jpg" alt="" width="24" height="24" decoding="async">made by john &amp; mj<\/p>/);
  const photo = declared('.made-by .founder-photo');
  assert.deepEqual([photo.width, photo.height], ['1.5rem', '1.5rem'], 'tiny 24px faces, round like the note avatar');
  assert.equal(declared('.hero .form-note:empty').position, 'absolute', 'an empty message slot hands its room to the strip');
  for (const rem of [23.4, 60, 90]) {
    const strip = { ...declaredAt('.made-by', rem), ...declaredAt('.hero .made-by', rem) };
    const slot = declaredAt('.hero .form-note', rem);
    for (const prop of ['min-height', 'order', 'margin-top']) assert.equal(strip[prop], slot[prop], `${rem}rem: the strip has the slot's ${prop}`);
  }
  assert.match(css, /\n  :where\(\[data-phone=tall\]\) \.hero \.form-note\{order:0\}\n  :where\(\[data-phone=tall\]\) \.hero \.made-by\{order:0;align-items:flex-start\}\n/, 'on a tall phone it moves up with the slot');
  assert.match(css, /\n\.form-note:not\(:empty\)\+\.made-by\{display:none\}\n/, 'a message takes its place');
});

test('the hero reserves the full height of its join message so nothing moves when it shows: one line and 20px of padding on a laptop, two lines on a phone, held by the last grid row so the box itself hugs its words', () => {
  assert.equal(declaredAt('.hero .form-note', 90)['min-height'], '2.75rem');
  assert.equal(declaredAt('.hero .form-note', 23.4)['min-height'], '4.25rem');
  assert.equal(declaredAt('.hero .waitlist', 23.4)['grid-template-rows'], 'auto auto minmax(4.25rem,auto)');
  const shown = declared('.form-note[data-state=ok]');
  assert.deepEqual([shown.padding, shown['line-height'], shown['text-wrap']], ['.625rem .75rem', '1.5rem', 'balance']);
});

test('on a short screen the globe shrinks with the height so the join pills stay on the first screen', () => {
  for (const rem of [23.4, 60, 90]) assert.match(declaredAt('.hero', rem)['--belfy'], /^clamp\([\d.]+rem,calc\((?:100svh|var\(--vh,100svh\)) - [\d.]+rem\),/, `${rem}rem`);
});

test('the browser tab and share title say the same thing as the big top line', () => {
  const h1 = copy.match(/<h1 id="hero-title">([^<]+)<\/h1>/)[1];
  assert.equal(html.match(/<title>([^<]+)<\/title>/)[1], `HeyBelfy: ${h1}`);
  assert.equal(html.match(/<meta property="og:title" content="([^"]+)">/)[1], `HeyBelfy: ${h1}`);
});
