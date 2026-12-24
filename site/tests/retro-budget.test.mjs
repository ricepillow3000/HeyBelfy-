import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, motion, sections, still } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';

const parts = sections();
const by = (cls) => parts.find((p) => p.cls === cls)?.html ?? '';
const count = (text, re) => (text.match(re) || []).length;
const tokens = (text) => [...text.matchAll(/\sclass="([^"]*)"/g)].flatMap((m) => m[1].split(/\s+/));
const has = (text, name) => tokens(text).filter((t) => t === name).length;

test('the retro lives in containers and props: one Win98 window (the note), the four photo windows that only open from their folders, and four title barred cards; Belfy has a hum bubble, not a window', () => {
  assert.equal(has(html, 'window'), 6, 'the updates window is the sixth, and it only opens when asked');
  assert.equal(has(html, 'window-bar'), 11, 'six windows and four cards, each with its own title bar; John 2026-12-22, replicate nostalgiasoup: plus the welcome window');
  assert.equal(has(by('hero'), 'window'), 0, 'John 2026-12-22: the Explorer box is gone, and still no software window behind Belfy');
  assert.equal(has(by('note'), 'window'), 1, 'one frame in the note section');
  assert.equal(count(by('meet'), /<article class="tile /g), 4, 'four title barred cards in the bento');
  assert.equal(has(by('meet'), 'sticky'), 0, 'no note stuck on a card: each card is a quiet room');
  assert.equal(has(by('meet'), 'tile-doodle'), 0, 'and no doodle tile');
  assert.equal(count(by('meet'), /window-bar"/g), 4, 'only the four cards have title bars');
  assert.equal(has(by('join'), 'window'), 0, 'the last band has room to breathe');
});

test('HB-337: the hero has at most six desk pieces at its edges, and the rest are spread over the page', () => {
  const hero = by('hero');
  const pieces = ['mountain', 'nokia', 'toy'].reduce((n, c) => n + has(hero, c), 0);
  assert.ok(pieces >= 2 && pieces <= 6, `${pieces} pieces in the hero`);
  for (const must of ['mountain', 'nokia']) assert.equal(has(hero, must), 1, `${must} stays`);
  for (const c of ['mountain', 'nokia']) assert.equal(has(by('meet') + by('note') + by('join'), c), 0, `only the hero has the ${c}`);
  assert.ok(has(by('meet') + by('note'), 'toy') >= 2, 'the later sections get toys of their own, so the hero is not a pile');
  assert.ok(has(by('meet') + by('note'), 'toy') <= 4, 'and never so many that a section feels busy');
  const centre = declaredAt('.hero-copy', 23.4);
  assert.equal(centre.display, 'contents', 'the copy has no box of its own: its words are the flex items on a phone');
  assert.equal(declared('.toy')['pointer-events'], undefined);
});

test('after the hero each section has at most one prop, and the whole page has at most four sparkles', () => {
  for (const p of parts) assert.ok(has(p.html, 'stick') <= (p.cls === 'note' ? 4 : 1), `${p.cls} has too many clippings: only the note wears four, a mirrored pair on top and a mirrored pair below`);
  assert.equal(count(html, /sparkle|<svg class="gem"|<svg class="bub"|class="px-art"/g), 0, 'no scattered stars, gems or bubbles');
  assert.equal(count(html, /class="sticky|class="note-it|class="scribble|class="polaroid/g), 0, 'no sticky notes at all');
  assert.equal(count(by('note'), /class="prop /g), 3, 'one small cat to find by the note, and John\'s small matterhorn on each side in the bare sky on a laptop');
  assert.equal(count(by('note'), /class="doodles"/g), 0, 'no doodle strip: the note is one plain window');
});

test('the taskbar is calm: start, join, the sound button and the clock, nothing that counts or moves', () => {
  const bar = html.match(/<nav class="taskbar"[\s\S]*?<\/nav>/)[0];
  assert.equal(count(bar, /class="glossy start"/g), 1);
  assert.equal(count(bar, /class="glossy join-now"/g), 1);
  assert.equal(count(bar, /class="bevel speaker"/g), 1);
  assert.equal(count(bar, /<time class="tray-clock"/g), 1);
  assert.doesNotMatch(bar, /class="task"|download|progressbar|secrets/);
  assert.equal(count(bar, /<(a|button)\b/g), 15, 'three controls, four menu links, three quick launch icons (John 2026-12-22, "mimic the menu bar") and a task for each of the five windows');
});

test('at most three things loop on the whole page: Belfy, and one gentle bob for the pixel Belfy in the rooms', () => {
  const loops = count(css, /infinite/g);
  assert.ok(loops + 1 <= 3, `${loops} css loops plus Belfy`);
  assert.equal(loops, 2);
  assert.match(css, /\.belfy-px img\{animation:bob 4\.8s ease-in-out infinite\}/, 'one loop is the pixel Belfy bob');
  assert.match(css, /\.eye\{animation:blink 6s var\(--blink,0s\) infinite\}/, 'the other is the seal blink, only until its Rive file takes over');
  assert.doesNotMatch(css, /@keyframes (float|drift|bars|waves|ticker)\b/, 'the old loops are gone');
});

test('Belfy floats: her whole bubble rides the same bob as the pixel Belfy, 2px to 4px up and down once every 3 to 4 seconds, on top of her pull so a drag still moves her, with motion allowed only', () => {
  const frames = css.match(/@keyframes bob\{0%,100%\{translate:0 var\((--[\w-]+),([^)]+)\)\}50%\{translate:0 var\((--[\w-]+),([^)]+)\)\}\}/);
  assert.ok(frames, 'the bob reads its low and high spots from two variables');
  const [, low, lowDefault, high, highDefault] = frames;
  const px = (v) => parseFloat(v) * (v.endsWith('rem') ? 16 : 1);
  for (const name of [low, high]) {
    const setters = rulesIn(css).filter((r) => name in r.decls).flatMap((r) => r.sels);
    assert.deepEqual([...new Set(setters)], ['.win-logo'], `${name} belongs to the bob alone, so no shadow or colour of the same name ever reaches it`);
  }
  assert.ok(Math.abs(px(lowDefault) - px(highDefault) - 3.2) < 0.01, 'the pixel Belfy keeps her 3px hop');
  for (const rem of [20, 23.4, 48, 64, 90]) {
    const own = declaredAt('.win-logo', rem);
    const travel = px(own[low] ?? lowDefault) - px(own[high] ?? highDefault);
    assert.ok(travel >= 2 && travel <= 4, `${rem}rem: she floats ${travel}px`);
  }
  const laptop = declaredAt('.win-logo', 90);
  assert.deepEqual([laptop[high], laptop[low]], ['-.9px', '1.9px'], 'on a laptop she has 17px of air above and 18px below and needs 16px, so she floats 1px up and 2px down');
  const bubble = declared('.win-logo', motion);
  assert.equal(bubble.animation, 'bob 4.8s ease-in-out infinite', 'the one bob loop, no new loop');
  const seconds = parseFloat(bubble['animation-duration'] ?? '4.8');
  assert.ok(seconds >= 3 && seconds <= 4, `one float takes ${seconds}s`);
  assert.equal(bubble['animation-composition'], 'add', 'the bob adds to the pull instead of replacing it');
  assert.equal(declared('.win-logo', still.replace(motion, '')).animation, undefined, 'still for anyone who asks for less motion');
});

test('motion only runs when the visitor allows it, and the one entrance is the stage, 0.45s ease-out', () => {
  const rest = still.replace(motion, '');
  assert.doesNotMatch(rest.replace(/animation:none/g, ''), /animation\s*:|animation-name/, 'nothing animates outside the no-preference block');
  const stage = rulesIn(motion).find((r) => r.sels.includes('.stage'));
  assert.match(stage.decls.animation, /^enter \.45s ease-out \.25s backwards$/);
  assert.match(css, /@keyframes enter\{from\{opacity:0;translate:0 8px\}\}/);
  assert.equal(rulesIn(motion).some((r) => r.sels.some((q) => q.startsWith('.hero-copy'))), false, 'the hero copy never fades in');
});

test('Belfy and her window rise 0.25s behind the first words, with motion allowed only', () => {
  const rise = rulesIn(motion).find((r) => r.sels.includes('.stage'));
  assert.equal(rise?.decls.animation, 'enter .45s ease-out .25s backwards');
});

test('every bevel presses in .12s and every hover fade is .2s, the pills ease .12s and .15s, with motion allowed', () => {
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.glossy'))?.decls.transition, 'transform .12s,opacity .15s');
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.bevel'))?.decls.transition, 'transform .12s ease,scale .12s ease,background .2s');
});

test('the matterhorn flag and the held toys wave a few times and stop, they never loop', () => {
  assert.doesNotMatch(motion, /\.planted \.flag\{[^}]*infinite|\.mountain\.lifted\{[^}]*infinite/);
});
