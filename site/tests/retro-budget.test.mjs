import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, motion, sections, still } from './source.mjs';
import { anim, declared, declaredAt, rulesIn } from './css.mjs';

const parts = sections();
const by = (cls) => parts.find((p) => p.cls === cls)?.html ?? '';
const count = (text, re) => (text.match(re) || []).length;
const tokens = (text) => [...text.matchAll(/\sclass="([^"]*)"/g)].flatMap((m) => m[1].split(/\s+/));
const has = (text, name) => tokens(text).filter((t) => t === name).length;

test('John 2026-12-23: the page is a pitch told in small Win98 windows, one for each part, plus the five photo windows that only open from their folders and the updates window that only opens when asked; Belfy floats in the welcome window, with no window of her own, and so far comes right after the fix since 2026-12-27', () => {
  assert.equal(has(html, 'window'), 7, 'the notes, the five photos and the updates');
  const names = [...html.matchAll(/<span class="window-name"[^>]*>([^<]+)</g)].map((m) => m[1]);
  assert.deepEqual(names, ['welcome', 'the problem', 'the fix', 'so far', 'mornings', 'desk', 'front door', 'shelf', 'who it&#39;s for', 'stickers', 'why a seal', 'notes', 'the ask', 'updates', 'sandworm.jpg', 'nap time.jpg', 'mirror check.jpg', 'mj.jpg', 'where we build.jpg'], 'every window, in order');
  assert.equal(has(html, 'window-bar'), names.length, 'each window has its own title bar and no bar is spare');
  assert.equal(has(by('hero'), 'window'), 0, 'John 2026-12-22: no software window behind Belfy');
  assert.equal(has(by('note'), 'window'), 1, 'one frame around the notes');
  assert.equal(has(by('meet'), 'sticky'), 0, 'no note stuck on a card: each card is a quiet room');
  assert.equal(has(by('meet'), 'tile-doodle'), 0, 'and no doodle tile');
});

test('HB-337, John 2026-12-23: the hero stays calm with the time machine and five folders, the four Windows 98 toys wait in the stickers window, and John 2026-12-27: the matterhorn is gone', () => {
  const hero = by('hero');
  const later = by('meet') + by('note');
  assert.deepEqual([has(hero, 'time-machine'), has(hero, 'toy')], [1, 5]);
  assert.deepEqual([has(later, 'time-machine'), has(later, 'toy')], [0, 4]);
  assert.deepEqual([...later.matchAll(/class="toy (toy-[\w-]+)"[^>]*><img src="img\/([\w-]+)\.svg"/g)].map((m) => [m[1], m[2]]), ['toy-pc', 'toy-mine', 'toy-floppy', 'toy-bin'].map((name) => [name, name]), 'each toy wears its own drawing');
  assert.doesNotMatch(html + css, /matterhorn|mountain|note-peak|#peak/);
  const centre = declaredAt('.hero-copy', 23.4);
  assert.equal(centre.display, 'contents', 'the copy has no box of its own: its words are the flex items on a phone');
  assert.equal(declared('.toy')['pointer-events'], undefined);
});

test('after the hero each section has at most one prop, and the whole page has at most four sparkles', () => {
  for (const p of parts) assert.ok(has(p.html, 'stick') <= (p.cls === 'note' ? 4 : 1), `${p.cls} has too many clippings: only the note wears four, a mirrored pair on top and a mirrored pair below`);
  assert.equal(count(html, /sparkle|<svg class="gem"|<svg class="bub"|class="px-art"/g), 0, 'no scattered stars, gems or bubbles');
  assert.equal(count(html, /class="sticky|class="note-it|class="scribble|class="polaroid/g), 0, 'no sticky notes at all');
  assert.equal(count(by('note'), /class="prop /g), 1, 'one small cat to find by the note');
  assert.equal(count(by('note'), /class="doodles"/g), 0, 'no doodle strip: the note is one plain window');
});

test('John 2026-12-27, "make the bottom bar exactly like this": the bar stays calm: start, four little icons and the clock, with the eight links tucked in the start menu, and nothing that counts or moves', () => {
  const bar = html.match(/<nav class="taskbar"[\s\S]*?<\/nav>/)[0];
  assert.equal(count(bar, /<button class="start"/g), 1);
  assert.equal(count(bar, /class="quick( speaker)?"/g), 4);
  assert.equal(count(bar, /<time class="tray-clock"/g), 1);
  assert.doesNotMatch(bar, /download|progressbar|secrets/);
  const tasks = [...bar.matchAll(/<a class="task" href="#([\w-]+)">/g)].map((m) => m[1]);
  assert.deepEqual(tasks, ['problem', 'fix', 'so-far', 'who', 'ask', 'notes']);
  assert.equal(count(bar, /\btask\b/g), tasks.length, 'every window row is a plain flat row');
  assert.equal(count(bar, /<(a|button)\b/g), 13, 'start, the four icons and the eight menu links');
  for (const r of rulesIn(css)) if (r.sels.some((s) => /\.(taskbar|start|quick|speaker|grip|tray|tray-clock)(?![\w-])/.test(s))) assert.equal(r.decls.animation, undefined, `${r.sels.join()} stays still`);
});

test('John 2026-12-23: only three kinds of thing loop on the whole page: Belfy herself, one gentle bob she shares with the little Belfys in the rooms, and the seal blink. John 2026-12-30: his phone loops too, but only while it rings, until you find her', () => {
  const loops = rulesIn(css).filter((r) => /infinite/.test(JSON.stringify(r.decls))).flatMap((r) => r.sels.map((sel) => [sel, anim(sel).name]));
  const ringing = loops.filter(([sel]) => /data-alarm=.?ringing/.test(sel));
  assert.deepEqual(loops.filter((one) => !ringing.includes(one)).sort(), [['.belfy-px img', 'bob'], ['.eye', 'blink'], ['.win-logo', 'bob']]);
  assert.deepEqual(ringing.map(([, name]) => name).sort(), ['beep', 'flash', 'shake'], 'nothing else loops while it rings');
  assert.equal(count(css, /infinite/g), loops.length, 'no loop hides anywhere else');
  assert.match(css, /\.eye\{animation:blink 6s var\(--blink,0s\) infinite\}/, 'the seal blink runs only until its Rive file takes over');
  assert.doesNotMatch(css, /@keyframes (float|drift|bars|waves|ticker)\b/, 'the old loops are gone');
});

test('Belfy floats: her whole bubble rides the same bob as the little Belfys, 2px to 4px up and down once every 3 to 4 seconds, on top of her pull so a drag still moves her, with motion allowed only', () => {
  const frames = css.match(/@keyframes bob\{0%,100%\{translate:0 var\((--[\w-]+),([^)]+)\)\}50%\{translate:0 var\((--[\w-]+),([^)]+)\)\}\}/);
  assert.ok(frames, 'the bob reads its low and high spots from two variables');
  const [, low, lowDefault, high, highDefault] = frames;
  const px = (v) => parseFloat(v) * (v.endsWith('rem') ? 16 : 1);
  for (const name of [low, high]) {
    const setters = rulesIn(css).filter((r) => name in r.decls).flatMap((r) => r.sels);
    assert.deepEqual([...new Set(setters)], ['.win-logo'], `${name} belongs to the bob alone, so no shadow or colour of the same name ever reaches it`);
  }
  assert.ok(Math.abs(px(lowDefault) - px(highDefault) - 3.2) < 0.01, 'the little Belfy keeps her 3px hop');
  for (const rem of [20, 23.4, 48, 64, 90]) {
    const own = declaredAt('.win-logo', rem);
    const travel = px(own[low] ?? lowDefault) - px(own[high] ?? highDefault);
    assert.ok(travel >= 2 && travel <= 4, `${rem}rem: she floats ${travel}px`);
  }
  const laptop = declaredAt('.win-logo', 90);
  assert.deepEqual([laptop[high], laptop[low]], ['-.9px', '1.9px'], 'on a laptop she has 17px of air above and 18px below and needs 16px, so she floats 1px up and 2px down');
  const bubble = declared('.win-logo', motion);
  assert.match(bubble.animation, /^bob [\d.]+s ease-in-out infinite$/, 'the one bob loop, no new loop');
  const seconds = anim('.win-logo').ms / 1000;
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

test('every bevel presses in .12s and every hover fade is .2s, with motion allowed', () => {
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.bevel'))?.decls.transition, 'transform .12s ease,scale .12s ease,background .2s');
});

test('the toys and stickers hop or wobble once when tapped and stop, they never loop', () => {
  const moves = rulesIn(motion).filter((r) => r.decls.animation && r.sels.some((s) => /\.(?:hop|wobble|lifted|toy|gif|stick|time-machine)(?![\w-])/.test(s)));
  const named = moves.flatMap((r) => r.sels);
  for (const sel of ['.hop', '.toy-bin.wobble']) assert.ok(named.includes(sel), `${sel} still moves`);
  for (const r of moves) assert.doesNotMatch(r.decls.animation, /infinite/, r.sels.join());
});
