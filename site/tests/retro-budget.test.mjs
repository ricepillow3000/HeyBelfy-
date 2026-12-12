import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, motion, sections } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';

const parts = sections();
const by = (cls) => parts.find((p) => p.cls === cls)?.html ?? '';
const count = (text, re) => (text.match(re) || []).length;
const tokens = (text) => [...text.matchAll(/\sclass="([^"]*)"/g)].flatMap((m) => m[1].split(/\s+/));
const has = (text, name) => tokens(text).filter((t) => t === name).length;

test('the retro lives in containers and props: one Win98 window (the note) and four title barred cards; Belfy has a hum bubble, not a window', () => {
  assert.equal(has(html, 'window'), 1);
  assert.equal(has(html, 'window-bar'), 5, 'one window and four cards, each with its own title bar');
  assert.equal(has(by('hero'), 'window'), 0, 'no software window behind Belfy');
  assert.equal(has(by('note'), 'window'), 1, 'one frame in the note section');
  assert.equal(count(by('meet'), /<article class="tile /g), 4, 'four title barred cards in the bento');
  assert.equal(has(by('meet'), 'sticky'), 0, 'no note stuck on a card: each card is a quiet room');
  assert.equal(has(by('meet'), 'tile-doodle'), 0, 'and no doodle tile');
  assert.equal(count(by('meet'), /window-bar"/g), 4, 'only the four cards have title bars');
  assert.equal(has(by('join'), 'window'), 0, 'the last band has room to breathe');
});

test('the hero has at most six desk pieces, all at its edges: the matterhorn, the Nokia and the four Rive toys', () => {
  const hero = by('hero');
  const pieces = ['mountain', 'nokia', 'toy'].reduce((n, c) => n + has(hero, c), 0);
  assert.ok(pieces >= 2 && pieces <= 6, `${pieces} pieces`);
  for (const must of ['mountain', 'nokia']) assert.equal(has(hero, must), 1, `${must} stays`);
  for (const c of ['mountain', 'nokia', 'toy']) assert.equal(has(by('meet') + by('note') + by('join'), c), 0, `no ${c} after the hero`);
  const centre = declaredAt('.hero-copy', 23.4);
  assert.equal(centre.display, 'contents', 'the copy has no box of its own: its words are the flex items on a phone');
  assert.equal(declared('.toy')['pointer-events'], undefined);
});

test('after the hero each section has at most one prop, and the whole page has at most four sparkles', () => {
  for (const p of parts) assert.ok(has(p.html, 'stick') <= (p.cls === 'note' ? 4 : 1), `${p.cls} has too many clippings: only the note wears four, a mirrored pair on top and a mirrored pair below`);
  assert.equal(count(html, /sparkle|<svg class="gem"|<svg class="bub"|class="px-art"/g), 0, 'no scattered stars, gems or bubbles');
  assert.equal(count(html, /class="sticky|class="note-it|class="scribble|class="polaroid/g), 0, 'no sticky notes at all');
  assert.equal(count(by('join'), /class="prop /g), 2, 'two props in the last band, one each side of the form');
  assert.equal(count(by('note'), /class="prop /g), 3, 'one small cat to find by the note, and John\'s small matterhorn on each side in the bare sky on a laptop');
  assert.equal(count(by('note'), /class="doodles"/g), 0, 'no doodle strip: the note is one plain window');
});

test('the taskbar is calm: start, join, the sound button and the clock, nothing that counts or moves', () => {
  const bar = html.match(/<nav class="taskbar"[\s\S]*?<\/nav>/)[0];
  assert.equal(count(bar, /class="bevel start"/g), 1);
  assert.equal(count(bar, /class="bevel join-now"/g), 1);
  assert.equal(count(bar, /class="bevel speaker"/g), 1);
  assert.equal(count(bar, /<time class="tray-clock"/g), 1);
  assert.doesNotMatch(bar, /class="task"|download|progressbar|secrets/);
  assert.equal(count(bar, /<(a|button)\b/g), 7, 'three controls and four menu links');
});

test('at most three things loop on the whole page: Belfy, and one gentle bob for the pixel Belfy in the rooms', () => {
  const loops = count(css, /infinite/g);
  assert.ok(loops + 1 <= 3, `${loops} css loops plus Belfy`);
  assert.equal(loops, 2);
  assert.match(css, /\.belfy-px img\{animation:bob 2\.4s ease-in-out infinite\}/, 'one loop is the pixel Belfy bob');
  assert.match(css, /\.eye\{animation:blink 6s var\(--blink,0s\) infinite\}/, 'the other is the seal blink, only until its Rive file takes over');
  assert.doesNotMatch(css, /@keyframes (float|drift|bars|waves|ticker)\b/, 'the old loops are gone');
});

test('motion only runs when the visitor allows it, and the entrance is four items, 0.45s ease-out, 16ms apart', () => {
  const rest = css.replace(motion, '');
  assert.doesNotMatch(rest.replace(/animation:none/g, ''), /animation\s*:|animation-name/, 'nothing animates outside the no-preference block');
  const base = rulesIn(motion).find((r) => r.sels.includes('.hero-copy>*'));
  assert.match(base.decls.animation, /^enter \.45s ease-out calc\(var\(--i,0\) \* 16ms\) backwards$/);
  assert.match(css, /@keyframes enter\{from\{opacity:0;translate:0 8px\}\}/);
  const delays = [...motion.matchAll(/\.hero-copy>:nth-child\((\d+)\)\{--i:(\d+)\}/g)].map((m) => [+m[1], +m[2]]);
  const copy = by('hero').match(/<div class="hero-copy">([\s\S]*?)<\/div>\s*<div class="capsule">/)[1];
  const kids = count(copy, /\n      <(p|h1|form)\b(?![^>]*belfy-hum)/g);
  assert.ok(kids <= 6, 'six items at most');
  assert.equal(kids, 4, 'eyebrow, headline, line and form');
  assert.deepEqual(delays, Array.from({ length: kids - 1 }, (_, i) => [i + 2, i + 1]), 'every item after the first waits one more step');
});

test('Belfy and her window rise 0.25s behind the first words, with motion allowed only', () => {
  const rise = rulesIn(motion).find((r) => r.sels.includes('.stage'));
  assert.equal(rise?.decls.animation, 'enter .45s ease-out .25s backwards');
});

test('every bevel presses in .12s and every hover fade is .2s, the pills ease .12s and .15s like heyclicky, with motion allowed', () => {
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.glossy'))?.decls.transition, 'transform .12s,opacity .15s');
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.bevel'))?.decls.transition, 'transform .12s ease,background .2s');
});

test('the matterhorn flag and the held toys wave a few times and stop, they never loop', () => {
  assert.doesNotMatch(motion, /\.planted \.flag\{[^}]*infinite|\.mountain\.lifted\{[^}]*infinite/);
});
