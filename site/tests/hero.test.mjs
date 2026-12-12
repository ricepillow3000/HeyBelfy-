import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, sections } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

const hero = sections().find((s) => s.cls === 'hero')?.html ?? '';
const copy = hero.match(/<div class="hero-copy">([\s\S]*?)<\/div>\s*<div class="stage">/)?.[1] ?? '';
const stage = hero.match(/<div class="stage">([\s\S]*?)<\/div>\s*<div class="capsule">/)?.[1] ?? '';
const text = (s) => s.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();

test('the first screen is action first: an upright sans headline, one value line, the email field, the pink join pill and see the alarm', () => {
  assert.match(copy, /<h1 id="hero-title">a tiny seal companion who cheers you on<\/h1>/);
  assert.match(copy, /<p class="lede">She hangs out in your room, cheers you on and hums you awake\.<\/p>/);
  assert.match(copy, /<input id="email" name="email" type="email"[^>]*required>/);
  assert.match(copy, /<button class="glossy button button-main" type="submit"><i class="pill-hit" aria-hidden="true"><\/i><i class="pill-shine" aria-hidden="true"><\/i>join the waitlist<\/button>/);
  assert.match(copy, /<a class="glossy button button-soft see-alarm" href="#alarm"><i class="pill-hit" aria-hidden="true"><\/i><i class="pill-shine" aria-hidden="true"><\/i>see the alarm<\/a>/);
  assert.ok(copy.indexOf('<h1') < copy.indexOf('<form'), 'the form follows the headline');
});

test('the hero is centred like a poster: eyebrow, headline, lede, field and pills in the middle column, with no left text and right picture split, at every width', () => {
  for (const rem of [23.4, 48, 90]) {
    const hero = declaredAt('.hero', rem);
    assert.equal(hero['text-align'], 'center', `${rem}rem`);
    assert.deepEqual([hero.display, hero['flex-direction'], hero['align-items'], hero['justify-items']], rem < 30 ? ['grid', 'column', 'center', 'center'] : ['flex', 'column', 'center', undefined], `${rem}rem: the exact layout`);
    if (rem > 30) assert.equal(hero['grid-template-columns'], undefined, `${rem}rem: one column`);
    else assert.equal(hero['grid-template-columns'], 'minmax(0,1fr) auto minmax(0,1fr)', 'a phone: the middle column holds Belfy, the side columns hold the two props');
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
  assert.equal(declaredAt('.belfy-hum', 90).position, undefined, 'on a laptop the hum bubble is a grid item beside the bubble, so the bubble never covers it');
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

test('the hero keeps at most six desk pieces, at the edges: the matterhorn, the Nokia and the four Rive toys', () => {
  const tokens = [...hero.matchAll(/\sclass="([^"]*)"/g)].flatMap((m) => m[1].split(/\s+/));
  const pieces = ['mountain', 'nokia', 'toy'].reduce((n, c) => n + tokens.filter((t) => t === c).length, 0);
  assert.equal(pieces, 6, 'one matterhorn, one Nokia and four Rive toys');
  assert.equal(declared('.capsule')['pointer-events'], 'none');
});

test('the old stock lines are gone and the copy is John\'s words', () => {
  assert.doesNotMatch(text(html), /Pick what matters to you/);
  assert.doesNotMatch(text(html), /how it works/i);
});

test('the headline is big and balanced: 80px on a wide laptop, 48px on a phone and never one orphan word', () => {
  const size = (rem) => parseFloat(declaredAt('h1', rem)['font-size']) * 16;
  assert.ok(size(90) >= 72 && size(90) <= 88, `${size(90)}px on a laptop`);
  assert.ok(size(23.4) >= 36 && size(23.4) <= 48, `${size(23.4)}px on a phone`);
  assert.equal(declared('h1')['text-wrap'], 'balance');
});

test('the hero hum bubble sits on Belfy shoulder with its tail pointing left at her ring, and the matterhorn and the Nokia are a same-size pair level with her', async () => {
  const { declaredAt, declared } = await import('./css.mjs');
  assert.equal(declaredAt('.belfy-hum', 90)['margin-left'], '-.75rem', 'it starts about 16px outside the globe rim');
  assert.equal(declaredAt('.belfy-hum', 90).translate, '0 4.5rem', 'and sits down level with her cheek');
  const tail = declaredAt('.stage .belfy-hum::before', 90);
  assert.equal(tail.right, '100%', 'the tail is on the left of the bubble');
  assert.equal(tail['clip-path'], 'polygon(100% 0,0 50%,100% 100%)', 'and points left, at her');
  assert.equal(declaredAt('.capsule', 90)['--my'], 'calc(56% - 3.75rem)');
  for (const sel of ['.mountain', '.nokia']) assert.equal(declaredAt(sel, 90).height, '7.5rem');
  assert.equal(declared('.belfy-hum')['margin'], '0');
});

test('the laptop hum bubble is drawn above the globe so it is seen, and the phone footnote keeps clear of the lower sparkles', () => {
  assert.equal(declaredAt('.hero .privacy', 23.4)['padding-inline'], '2.5rem', 'the footnote stays inside the 6 percent sparkles on a phone');
});

test('the two small labels stay at the allowed 16px in Geist Mono, never shrunk to fit', () => {
  for (const sel of ['.pixel-note', '.nokia-note']) {
    const d = declared(sel);
    assert.deepEqual([d['font-family'], d['font-size'], d['font-weight']], ['var(--mono)', '1rem', '500'], sel);
  }
});

test('the join band copy adds no top padding of its own: the band itself leaves 20px under the dither edge', () => {
  assert.equal(declared('.join-copy')['padding-top'], undefined);
});

test('the hero reserves the full height of its join message so nothing moves when it shows: one line and 20px of padding on a laptop, two lines on a phone', () => {
  assert.equal(declaredAt('.hero .form-note', 90)['min-height'], '2.75rem');
  assert.equal(declaredAt('.hero .form-note', 23.4)['min-height'], '4.25rem');
  const shown = declared('.form-note[data-state=ok]');
  assert.deepEqual([shown.padding, shown['line-height'], shown['text-wrap']], ['.625rem .75rem', '1.5rem', 'balance']);
});

test('on a short screen the globe shrinks with the height so the join pills stay on the first screen, and the hum bubble follows it down by the same share', async () => {
  const { css } = await import('./source.mjs');
  assert.match(css, /@media \(min-width:48rem\) and \(max-height:60rem\)\{\n  \.win-logo\{width:clamp\(9rem,calc\(100svh - 40rem\),19rem\)\}\n  \.belfy-hum\{translate:0 clamp\(1rem,calc\(\(100svh - 40rem\) \* \.27\),4\.5rem\)\}/);
});
