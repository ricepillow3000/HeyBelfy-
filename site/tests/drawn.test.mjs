import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css, motion } from './source.mjs';
import { declared } from './css.mjs';
import { boot, node } from './boot.mjs';

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const PAGES = ['index.html', 'privacy.html', 'terms.html', 'confirm.html'];
const ART = ['wordmark.svg', 'join-round.svg', 'join-square.svg', 'google-box.svg', 'favicon.svg', 'belfy-small.svg', 'read-notes.svg', 'see-alarm.svg'];

test('John 2026-12-27: the logo is his drawn letters, one shared picture on every page', () => {
  for (const page of PAGES) {
    const link = read(page).match(/<a class="wordmark"[^>]*>[\s\S]*?<\/a>/)[0];
    assert.match(link, /aria-label="heybelfy, back [^"]+"><img class="bubble-word" src="img\/wordmark\.svg" width="\d+" height="\d+" alt=""><\/a>/, page);
  }
});

test('John 2026-12-27: the seal in the hero is his drawing, the same one as in brand/, with no glass on top and no Rive copy that swaps in', () => {
  const shown = html.replace(/\r\n/g, '\n').match(/<span class="logo-body">\s*(<svg[\s\S]*?<\/svg>)/)[1];
  assert.equal(shown, read('../brand/belfy-logo.svg').trim());
  assert.doesNotMatch(html, /class="(rim|gloss)"/);
  assert.doesNotMatch(read('app.js'), /belfy\.riv/);
});

test('John 2026-12-27: two joins on the page, his round one on the form and his rectangle one on the ask, and each says its name out loud', () => {
  const joins = [...html.matchAll(/<(button|a) class="drawn"[^>]*>[\s\S]*?<\/\1>/g)].map((m) => m[0]);
  assert.equal(joins.length, 2);
  assert.match(joins[0], /^<button class="drawn" type="submit"><img src="img\/join-round\.svg" width="\d+" height="\d+" alt="join the waitlist"><\/button>$/);
  assert.match(joins[1], /^<a class="drawn" href="#email"><img src="img\/join-square\.svg" width="\d+" height="\d+" alt="join the waitlist"><\/a>$/);
  assert.ok(html.indexOf(joins[1]) > html.indexOf('tile-ask'));
});

test('Google keeps its own G, and his wobbly pen box goes around the button', () => {
  assert.match(html, /<a class="google" href="\/api\/google"><img src="img\/google-g\.png"/);
  assert.match(declared('.google').background, /url\(img\/google-box\.svg\)/);
  assert.equal(declared('.google').border, undefined);
});

test('John 2026-12-27, "just remove the white streaks": solid colour inside his lines, and every drawing stays small', () => {
  for (const name of ART) {
    const svg = read(`img/${name}`);
    assert.doesNotMatch(svg, /stroke/, `${name} is filled shapes, no crayon strokes`);
    assert.ok(svg.length < 40000, `${name} is ${svg.length} bytes`);
  }
  assert.doesNotMatch(read('../brand/belfy-logo.svg'), /stroke/);
});

const seat = ({ still = false } = {}) => {
  const set = {};
  const bubble = node({
    getAnimations: () => [],
    getBoundingClientRect: () => ({ left: 700, top: 100, right: 1100, bottom: 450, width: 400, height: 350 }),
    querySelector: () => node(),
    style: { setProperty: (k, v) => { set[k] = v; } },
  });
  const email = node({ getBoundingClientRect: () => ({ left: 640, top: 560, right: 900, bottom: 604, width: 260, height: 44 }) });
  const env = boot({ motion: !still, pieces: { '.win-logo': bubble, '#email': email }, fetch: async () => ({ ok: false }) });
  const move = (x, y) => { for (const fn of env.windowEvents.pointermove ?? []) fn({ clientX: x, clientY: y, pointerType: 'mouse' }); };
  return { env, set, move };
};

test('her eyes start on the email box, then follow the pointer, and never leave her face', () => {
  const { set, move } = seat();
  assert.ok(parseFloat(set['--gy']) > 0, 'down at the box');
  move(5000, -5000);
  assert.ok(parseFloat(set['--gx']) > 4 && parseFloat(set['--gx']) <= 7, set['--gx']);
  assert.ok(parseFloat(set['--gy']) < -3 && parseFloat(set['--gy']) >= -5, set['--gy']);
  assert.match(css, /\.gaze\{transform:translate\(var\(--gx,0\),var\(--gy,0\)\)\}/);
});

test('for anyone who asks for less motion her eyes and fin stay still', () => {
  const { set, move } = seat({ still: true });
  move(5000, 300);
  assert.equal(set['--gx'], undefined);
  assert.match(motion, /\.fin\{animation:wave/);
  assert.doesNotMatch(css.replace(motion, ''), /\.fin\{animation/);
});

test('John 2026-12-27, his second drawing: every little Belfy is the one he drew, and no pixel or Rive copy takes her place', () => {
  assert.equal([...html.matchAll(/<button class="belfy-px"[^>]*><img src="img\/belfy-small\.svg" width="\d+" height="\d+" alt="" decoding="async"><\/button>/g)].length, 6);
  assert.match(html, /<img class="px-seal" src="img\/belfy-small\.svg"/);
  assert.doesNotMatch(html + css, /belfy-pixel/);
  assert.doesNotMatch(read('app.js'), /artboard: '(Belfy|Seal)'|sea\.riv/);
  assert.doesNotMatch(declared('.belfy-px img')['image-rendering'] ?? '', /pixelated/);
});

test('John 2026-12-27: read our notes and see the alarm are in his own handwriting, still real links with real words', () => {
  assert.match(html, /<a class="drawn drawn-notes" href="#founder"><img src="img\/read-notes\.svg" width="\d+" height="\d+" alt="read our notes"><\/a>/);
  assert.match(html, /<a class="see-alarm" href="#alarm"><span class="sr">see the alarm<\/span><span class="ink" aria-hidden="true"><\/span><\/a>/);
  const ink = declared('.see-alarm .ink');
  assert.equal(ink.background, 'currentColor', 'the writing takes the colour of the words around it, so dark mode can read it');
  assert.match(ink.mask, /url\(img\/see-alarm\.svg\)/);
});

test('John 2026-12-27, "put this in the privacy or terms area": one short line stays by the button, and the pages carry the rest', () => {
  const words = (t) => t.replace(/<[^>]+>/g, '').replace(/&#39;/g, "'");
  assert.equal(words(html.match(/<p class="privacy">([\s\S]*?)<\/p>/)[1]), "by joining, you're 13+ and agree to our terms and privacy.");
  assert.match(html, /<p class="privacy">[^\n]*<a href="terms\.html">terms<\/a> and <a href="privacy\.html">privacy<\/a>/);
  for (const page of ['privacy.html', 'terms.html']) {
    const text = words(read(page));
    assert.match(text, /we email you a link first/, page);
    assert.match(text, /13 or older|under 13/, page);
    assert.match(text, /To leave the list, email hello@heybelfy\.com/, page);
    assert.match(text, /only email you about Belfy/, page);
  }
});
