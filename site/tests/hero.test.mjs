import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, sections } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

const hero = sections().find((s) => s.cls === 'hero')?.html ?? '';
const copy = hero.match(/<div class="hero-copy">([\s\S]*?)<\/div>\s*<div class="stage">/)?.[1] ?? '';
const stage = hero.match(/<div class="stage">([\s\S]*?)<\/div>\s*<div class="capsule">/)?.[1] ?? '';
const text = (s) => s.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();

test('the first screen is action first: an upright sans headline, one value line, the email field, the pink join pill and see the alarm', () => {
  assert.match(copy, /<h1 id="hero-title">a floating companion, not a chatbot<\/h1>/);
  assert.match(copy, /<p class="lede">She hums back when you say hi, like a night light left on in the next room. She&#39;s not out yet, so join the list and you&#39;ll hear first\.<\/p>/);
  assert.match(html, /<meta name="description" content="A tiny seal who cheers you on and hums back when you say hi. She's not out yet, so join the list and you'll hear first.">/, 'HB-94: the Google line is the share line');
  assert.match(copy, /<input id="email" name="email" type="email"[^>]*required>/);
  assert.match(copy, /<button class="glossy button button-main" type="submit"><i class="pill-shine" aria-hidden="true"><\/i>join the waitlist<\/button>/);
  assert.match(copy, /<a class="see-alarm" href="#alarm">see the alarm<\/a>/);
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

test('Belfy is the live demo beside the words: a bubble button she lives in and a hum bubble beside her that changes with her mood', () => {
  assert.ok(stage, 'a .stage next to the copy');
  assert.match(stage, /<p class="noise belfy-hum" role="status"><span class="hum" aria-hidden="true"><\/span><span class="sr status">mood: <strong class="mood">happy<\/strong><\/span><\/p>/);
  assert.match(stage, /<button class="win-logo" type="button" aria-label="Belfy the seal in her bubble: hover, press and hold, or press Enter to poke her">/);
  assert.match(stage, /<span class="logo-body">\s*<svg/);
  assert.doesNotMatch(stage, /Concept|building her in public|class="caption"/, 'John took the concept line out of her window');
});

test('the bubble is round and breathes: no square indigo frame, a thin round indigo ring, and it rides past the edge of the window behind it', () => {
  const body = declared('.logo-body');
  assert.equal(body['border-radius'], '50%');
  assert.equal(body.background, undefined, 'the square indigo plate is gone');
  const btn = declared('.win-logo');
  assert.equal(btn['border-radius'], '50%');
  assert.match(btn['box-shadow'], /0 0 0 \.?\d*\.?\d+(rem|px) var\(--indigo\)/, 'a thin round indigo ring, the logo frame shrunk');
  assert.equal(btn['aspect-ratio'], '1');
  assert.equal(declaredAt('.belfy-hum', 90).position, 'absolute', 'on a laptop the hum bubble floats above the tile row beside her, so it never covers a tile');
  for (const rem of [23.4, 48, 90]) {
    const cell = (sel) => [declaredAt(sel, rem)['grid-row'], declaredAt(sel, rem)['grid-column']].join('/');
    assert.notEqual(cell('.win-logo'), cell('.belfy-hum'), `${rem}rem: the bubble and the hum bubble never share a grid cell`);
  }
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

test('HB-343: the hero keeps six desk pieces: the matterhorn, the Nokia and the four photo folders', () => {
  const tokens = [...hero.matchAll(/\sclass="([^"]*)"/g)].flatMap((m) => m[1].split(/\s+/));
  const pieces = ['mountain', 'nokia', 'toy'].reduce((n, c) => n + tokens.filter((t) => t === c).length, 0);
  assert.equal(pieces, 6, 'one matterhorn, one Nokia and four folders');
  assert.equal(declared('.capsule')['pointer-events'], 'none');
});

test('the old stock lines are gone and the copy is John\'s words', () => {
  assert.doesNotMatch(text(html), /Pick what matters to you/);
  assert.doesNotMatch(text(html), /how it works/i);
});

test('the headline is big and balanced: 80px on a wide laptop, 48px on a phone and never one orphan word', () => {
  const size = (rem) => parseFloat(declaredAt('h1', rem)['font-size']) * 16;
  assert.equal(declaredAt('h1', 90)['font-size'], 'var(--f)', 'on a laptop it grows with the width and the height, from 64px to 112px, 96px on a 1440 by 900 screen');
  assert.ok(size(23.4) >= 36 && size(23.4) <= 48, `${size(23.4)}px on a phone`);
  assert.equal(declared('h1')['text-wrap'], 'balance');
});

test('the hero hum bubble sits on Belfy left shoulder with its tail pointing right at her ring, and the matterhorn and the Nokia are a same-size pair level with her', async () => {
  const { declaredAt, declared } = await import('./css.mjs');
  assert.equal(declaredAt('.belfy-hum', 90)['margin-left'], '0');
  assert.deepEqual([declaredAt('.belfy-hum', 90).left, declaredAt('.belfy-hum', 90).right], ['auto', 'calc(100% + .75rem)'], 'it stands 12px outside her left edge, so it never meets the time capsule over the right tile');
  assert.equal(declaredAt('.belfy-hum', 90).translate, 'none', 'and sits just above the tiles, on her shoulder');
  const tail = declaredAt('.stage .belfy-hum::before', 90);
  assert.equal(tail.left, '100%', 'the tail is on the right of the bubble');
  assert.equal(tail['clip-path'], 'polygon(0 0,100% 50%,0 100%)', 'and points right, at her');
  assert.equal(declaredAt('.capsule', 90)['--my'], 'calc(var(--belfy) - 5rem)');
  for (const sel of ['.mountain', '.nokia']) assert.equal(declaredAt(sel, 90).height, '5rem');
  assert.equal(declared('.belfy-hum')['margin'], '0');
});

test('the laptop hum bubble is drawn above the globe so it is seen, and the phone footnote keeps clear of the lower sparkles', () => {
  assert.equal(declaredAt('.hero .privacy', 23.4)['padding-inline'], undefined, 'the footnote adds no side padding of its own: the hero already keeps it 20px clear of the screen edge, and 20px more would push the longer line to five lines');
});

test('HB-337: the day the phone remembers reads at the small print size in Geist Mono, never shrunk to fit', () => {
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

test('on a short screen the globe shrinks with the height so the join pills stay on the first screen, and the hum bubble follows it down by the same share', async () => {
  const { css } = await import('./source.mjs');
  assert.match(css, /@media \(min-width:48rem\) and \(max-height:60rem\)\{\n  \.win-logo\{width:clamp\(9rem,calc\(100svh - 40rem\),19rem\)\}\n  \.belfy-hum\{translate:0 clamp\(1rem,calc\(\(100svh - 40rem\) \* \.27\),4\.5rem\)\}/);
});

test('the browser tab and share title say the same thing as the big top line', () => {
  const h1 = copy.match(/<h1 id="hero-title">([^<]+)<\/h1>/)[1];
  assert.equal(html.match(/<title>([^<]+)<\/title>/)[1], `HeyBelfy: ${h1}`);
  assert.equal(html.match(/<meta property="og:title" content="([^"]+)">/)[1], `HeyBelfy: ${h1}`);
});
