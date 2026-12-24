import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { html, frame, css, motion } from './source.mjs';
import { declared, keyframes } from './css.mjs';
import { boot, node } from './boot.mjs';

const words = frame.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<[^>]+>/g, ' ');
const gone = (name) => !existsSync(new URL(`../img/${name}`, import.meta.url));

test('John, 2026-12-13: the stepped pixel curtains, the clouds and the edge strip are gone, the sky is one flat blue', () => {
  assert.doesNotMatch(css, /light-wide|light-tall|edge\.png/, 'no curtain or edge picture in the css');
  assert.doesNotMatch(css, /\.meet::before|\.join::before/);
  for (const f of ['light-wide.png', 'light-tall.png', 'edge.png']) assert.ok(gone(f), `${f} is deleted, not left orphaned`);
});

test('John, 2026-12-13: no white plus marks in the hero corners', () => {
  assert.doesNotMatch(html, /class="sparks?\b|class="spark /);
  assert.doesNotMatch(css, /\.spark/);
});

test('John, 2026-12-13: the start button is just the word start, no pink star', () => {
  const start = html.match(/<button class="glossy start"[\s\S]*?<\/button>/)[0];
  assert.doesNotMatch(start, /<svg/);
  assert.doesNotMatch(css, /svg\.pixel/);
});

test('John, 2026-12-13: no glow in her room and no blur anywhere, not even in her fallback drawing', () => {
  assert.doesNotMatch(html, /feGaussianBlur|feMorphology|stdDeviation|filter="/);
  assert.deepEqual([...html.matchAll(/<filter id="([^"]+)"/g)].map((m) => m[1]), ['vhs'], 'the only filter is the sharp VHS colour split');
  assert.doesNotMatch(html, /class="glow"|spot-lamp/);
  assert.doesNotMatch(css, /blur\(|\.glow|spot-lamp/);
});

test('John, 2026-12-13: the copy has no middle dots, no eyebrows, no hi friend and no cliche', () => {
  assert.doesNotMatch(words, /·/, 'no little dots between words');
  assert.doesNotMatch(html, /class="eyebrow"/);
  assert.doesNotMatch(css, /\.eyebrow/);
  assert.doesNotMatch(words, /meet belfy/i);
  assert.doesNotMatch(html, /hi friend/i);
  assert.doesNotMatch(html, /small moments that mean a lot/i);
  assert.ok((html.match(/even when no one/g) || []).length <= 1, 'said once, not twice');
  assert.doesNotMatch(words, /\bquiet\b|\breal\b|\breally\b/i);
});

test('John, 2026-12-13: fewer choices, the nav has no second link to the alarm', () => {
  assert.equal((html.match(/href="#alarm"/g) || []).length, 1, 'only the hero button points at the alarm');
});

test('the scroll fade is gone: a section shows once in steps, a Win98 zoom then its cover drops, nothing slides or fades', () => {
  assert.doesNotMatch(css, /animation-timeline|translate:0 22px|@keyframes (open|settle|pop-in)\b/);
  assert.doesNotMatch(css, /rv-late/);
  const wipe = keyframes('wipe');
  assert.ok(wipe.length >= 1, 'a wipe keyframe exists');
  assert.match(css.match(/@keyframes wipe\{[^}]*}[^}]*}[^}]*}/)?.[0] ?? '', /from\{clip-path:inset\(0\)}to\{clip-path:inset\(100% 0 0 0\)}/, 'a cover opens from the top, so the window under it takes taps all along');
  assert.match(declared('.js-reveal .reveal.in::after', motion)['pointer-events'] ?? '', /^none$/, 'the cover never eats a tap');
  const shown = declared('.js-reveal .reveal.in::after', motion);
  assert.match(shown.animation ?? '', /wipe [\d.]+s steps\(\d+(,end)?\)/, 'stepped, not eased');
  assert.doesNotMatch(shown.animation ?? '', /infinite|\d+ *$/, 'plays once');
  assert.equal(declared('.js-reveal .reveal', motion).opacity, '0', 'waits invisible until its turn');
  assert.doesNotMatch(css.replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/, ''), /js-reveal/, 'only people who allow motion ever see it hidden');
});

test('a focused or linked window shows at once, never waiting for its wipe', () => {
  const now = declared('.js-reveal .reveal:focus-within', motion);
  assert.equal(now.opacity, '1');
  assert.equal(declared('.js-reveal .reveal:focus-within::after', motion).display, 'none', 'its cover is gone');
  assert.ok(css.includes('.js-reveal .reveal:focus-within,.js-reveal .reveal:target{'), 'the link target gets the same rule');
});

test('the wipe plays once per section and never again', () => {
  const pieces = [node(), node()];
  const { observers, sandbox } = boot({ lists: { '.reveal': pieces } });
  const reveal = observers.find((o) => pieces.every((p) => o.watching.has(p)));
  assert.ok(reveal, 'every reveal is watched directly');
  reveal.fn([{ target: pieces[0], isIntersecting: false }]);
  assert.equal(pieces[0].classList.contains('in'), false, 'not before it shows');
  reveal.fn([{ target: pieces[0], isIntersecting: true }]);
  assert.equal(pieces[0].classList.contains('in'), true);
  assert.equal(reveal.watching.has(pieces[0]), false, 'then it stops being watched, so it can not replay');
  assert.equal(reveal.watching.has(pieces[1]), true);
  assert.equal(pieces[1].classList.contains('in'), false, 'the other one waits for its own turn');
  assert.equal(sandbox.document.documentElement.classList.contains('js-reveal'), true);
});

test('with reduced motion nothing is hidden, and the only thing watched is which window the taskbar shows pressed', () => {
  const { observers, sandbox } = boot({ motion: false });
  assert.equal(observers.length, 1);
  assert.ok(observers[0].options.threshold, 'the one observer is the taskbar one, it hides nothing');
  assert.equal(sandbox.document.documentElement.classList.contains('js-reveal'), false);
});

test('joining pulses the confirmation once, for people who allow motion', () => {
  const ok = declared('.form-note[data-state=ok]', motion);
  assert.match(ok.animation ?? '', /confirm [\d.]+s/, 'a pulse on the saved note');
  assert.doesNotMatch(ok.animation ?? '', /infinite/);
  assert.ok(keyframes('confirm').length, 'the pulse keyframe exists');
});

const shown = (minutes) => new Date(2026, 11, 13, 22, minutes).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });

test('the taskbar clock shows the visitor\'s own time, not a fixed 7:00', () => {
  const clock = node();
  boot({ pieces: { '.tray-clock': clock }, extra: { Date: class extends Date { constructor() { super(2026, 11, 13, 22, 41); } } } });
  assert.equal(clock.textContent, shown(41), 'ten forty one at night, in the visitor\'s own clock');
});

test('the taskbar clock catches up when the tab comes back, in text and in its datetime', () => {
  const clock = node();
  let minutes = 41;
  const env = boot({ pieces: { '.tray-clock': clock }, extra: { Date: class extends Date { constructor() { super(2026, 11, 13, 22, minutes); } } } });
  assert.equal(clock.dateTime, '22:41');
  minutes = 58;
  env.sandbox.document.fire('visibilitychange');
  assert.equal(clock.textContent, shown(58), 'the words moved on');
  assert.equal(clock.dateTime, '22:58', 'and so did the machine readable time');
});

test('with scripts off the taskbar clock is empty, never a made up time', () => {
  assert.match(html, /<time class="tray-clock"><\/time>/);
});

test('the pixel Belfys drift slowly, once every five seconds, so the room stays calm', () => {
  assert.match(motion, /\.belfy-px img\{animation:bob 4\.8s/);
  assert.doesNotMatch(css, /@keyframes pop-in/, 'and she no longer pops in as you scroll');
});

test('John, 2026-12-13: one join form, in the hero, and every join button and menu link goes to it', () => {
  assert.equal((html.match(/<form class="waitlist"/g) || []).length, 1);
  assert.doesNotMatch(html, /<section class="join"|id="join"|join-title|email-end|note-end|pixel-note/);
  assert.doesNotMatch(css, /\.join(?![-\w])|\.join-(copy|prop|peak)|\.pixel-note/);
  const joins = [...html.matchAll(/<a class="[^"]*\b(?:nav-join|join-now)\b[^"]*" href="([^"]+)"/g)].map((m) => m[1]);
  assert.deepEqual(joins, ['#email', '#email']);
  const menu = html.match(/<div class="start-menu"[\s\S]*?<\/ul>/)[0];
  assert.match(menu, /href="#email"/);
  assert.doesNotMatch(menu, /#join/);
});

test('HB-354: the taskbar clock ticks on its own at each new minute, so it never sits minutes behind until a refresh', () => {
  let minutes = 5;
  let seconds = 40;
  const waits = [];
  const clock = node();
  class DocumentTimeline {}
  const KeyframeEffect = class { constructor(el, frames, ms) { this.ms = ms; } };
  const Animation = class { constructor(effect, timeline) { waits.push({ ms: effect.ms, own: timeline instanceof DocumentTimeline }); this.finished = { then: (fn) => { waits.at(-1).next = fn; } }; } play() {} };
  boot({ pieces: { '.tray-clock': clock }, extra: { DocumentTimeline, KeyframeEffect, Animation, Date: class extends Date { constructor() { super(2026, 11, 13, 21, minutes, seconds); } } } });
  const at = (m) => new Date(2026, 11, 13, 21, m).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
  assert.equal(clock.textContent, at(5));
  assert.equal(waits[0].ms, 20000, 'it wakes right when the minute turns over, 20 seconds after 9:05:40');
  assert.ok(waits[0].own, 'on its own timeline, so nothing that waits for page motion waits on the clock');
  minutes = 6;
  seconds = 0;
  waits[0].next();
  assert.equal(clock.textContent, at(6), 'at 9:06 it shows 9:06 without a refresh');
  assert.equal(waits[1].ms, 60000, 'and then waits a full minute for the next one');
});
