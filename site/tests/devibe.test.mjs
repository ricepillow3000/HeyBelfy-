import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { html, frame, css, motion } from './source.mjs';
import { declared, keyframes, rulesIn } from './css.mjs';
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

test('John, 2026-12-13: no pink star on the start button, and John 2026-12-27: it is one small picture and the word Start, like his', () => {
  const start = html.match(/<button class="start"[^>]*>([\s\S]*?)<\/button>/)[1];
  assert.match(start, /^<img src="img\/bar-start\.svg" width="16" height="16" alt=""[^>]*>Start$/);
  assert.doesNotMatch(css, /svg\.pixel/);
});

test('John, 2026-12-13: no glow in her room and no blur in her fallback drawing, and John 2026-12-27: her glass bubble is gone, so nothing on the page is blurred', () => {
  assert.doesNotMatch(html, /feGaussianBlur|feMorphology|stdDeviation|filter="/);
  assert.doesNotMatch(html, /<filter\b/, 'the VHS filter is gone, so no drawn filter is left');
  assert.doesNotMatch(html, /class="glow"|spot-lamp/);
  assert.doesNotMatch(css, /\.glow|spot-lamp/);
  assert.deepEqual(rulesIn().filter((r) => /blur\(/.test(Object.values(r.decls).join())).map((r) => r.sels.join()), []);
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

test('John, 2026-12-13: fewer choices, one link says "see the alarm", and John 2026-12-23: "what she does" and "my room" go to her bedroom too, because the pitch comes first now', () => {
  const doors = [...html.matchAll(/<a\b([^>]*)href="#alarm"([^>]*)>([\s\S]*?)<\/a>/g)].map(([, a, b, inside]) => `${a}${b}`.match(/aria-label="([^"]+)"/)?.[1] ?? inside.replace(/<[^>]+>/g, '').trim());
  assert.deepEqual(doors, ['what she does', 'see the alarm', 'my room', 'what she does'], 'the top bar, the hero, the desk icon and the start menu, once each');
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

test('John 2026-12-24, no flicker when you click away: a window that has opened stays open, its cover and outline are gone for good', async () => {
  const tile = node({});
  const { observers } = boot({ lists: { '.reveal': [tile] } });
  observers.find((o) => o.watching.has(tile)).fn([{ target: tile, isIntersecting: true }]);
  await new Promise(setImmediate);
  assert.equal(tile.classList.contains('opened'), true);
  for (const part of ['::before', '::after']) assert.equal(declared(`.js-reveal .reveal.opened${part}`, motion).display, 'none');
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

const shown = (minutes, hour = 22) => new Date(2026, 11, 13, hour, minutes).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });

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

test('John 2026-12-23: the little Belfys in the rooms drift slowly, once every five seconds, and act a few times and stop, so the room stays calm', () => {
  assert.equal(declared('.belfy-px img', motion).animation, 'bob 4.8s ease-in-out infinite');
  assert.match(declared('.in .belfy-px', motion).animation, /^var\(--act,none\) var\(--pace,5s\) ease-in-out \.8s 3 both$/, 'she acts 3 times once her window shows');
  for (const [, pace] of html.matchAll(/--pace:([\d.]+)s/g)) assert.ok(+pace >= 3 && +pace <= 10, `one act in ${pace}s is calm`);
  assert.equal(declared('.visit .belfy-px', motion)['animation-iteration-count'], '1', 'after the fish she comes closer to you once and stays');
  assert.equal(declared('.visit:not(.in) .belfy-px', motion)['animation-play-state'], 'paused', 'and she waits until the picture is seen');
  const acts = [...html.matchAll(/--act:([\w-]+)/g)].map((m) => m[1]);
  assert.deepEqual(acts, ['near', 'nudge', 'hello', 'lookout']);
  for (const act of acts) assert.ok(keyframes(act).length, `${act} is a real move`);
});

test('John 2026-12-27, too many places to look: exactly two ways to join on the page, the submit button in the welcome form and the link in the ask window, one more inside the updates pop-up, and nothing else is called join', () => {
  assert.equal((html.match(/<form class="waitlist"/g) || []).length, 1);
  assert.doesNotMatch(html, /<section class="join"|id="join"|join-title|email-end|note-end|pixel-note/);
  assert.doesNotMatch(css, /\.join(?![-\w])|\.join-(copy|prop|peak)|\.pixel-note/);
  const controls = [...html.matchAll(/<(a|button|summary)\b([^>]*)>([\s\S]*?)<\/\1>/g)].map(([all, , attrs, inside]) => ({ all, attrs, name: (attrs.match(/aria-label="([^"]+)"/)?.[1] ?? inside.replace(/<img\b[^>]*\salt="([^"]*)"[^>]*>/g, '$1').replace(/<[^>]+>/g, '')).trim() }));
  const submits = controls.filter((c) => /type="submit"/.test(c.attrs));
  const links = controls.filter((c) => /href="[^"]*#email"/.test(c.attrs));
  assert.deepEqual([submits.length, links.length], [1, 2], 'one submit button, one link on the page and one in the pop-up');
  assert.deepEqual(controls.filter((c) => /\bjoin\b/i.test(c.name)), [submits[0], ...links], 'no other control says join');
  assert.deepEqual([submits[0], ...links].map((c) => c.name), Array(3).fill('join the waitlist'), 'and all three say the same thing out loud');
  const popup = html.match(/<dialog class="window photo gallery"[\s\S]*?<\/dialog>/)[0];
  assert.equal(popup.split(links[1].all).length, 2, 'the second link waits in the updates pop-up');
  assert.doesNotMatch(html.replace(popup, '').split(/<main\b/)[0] + html.slice(html.indexOf('</main>')).replace(popup, ''), /#email/, 'no join in the top bar, the footer or the bottom bar');
  assert.ok(html.match(/<form class="waitlist"[\s\S]*?<\/form>/)[0].includes(submits[0].attrs), 'the button is in the welcome form');
  assert.match(html.slice(html.indexOf('id="ask"'), html.indexOf('</section>', html.indexOf('id="ask"'))), /<a [^>]*href="#email"/, 'the link is in the ask window');
  assert.doesNotMatch(html, /<input[^>]*type="(submit|button|image)"/);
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
  assert.match(shown(5, 21), /^09:05\sPM$/, 'two digits, like his picture (John 2026-12-27)');
  assert.equal(clock.textContent, shown(5, 21));
  assert.equal(waits[0].ms, 20000, 'it wakes right when the minute turns over, 20 seconds after 9:05:40');
  assert.ok(waits[0].own, 'on its own timeline, so nothing that waits for page motion waits on the clock');
  minutes = 6;
  seconds = 0;
  waits[0].next();
  assert.equal(clock.textContent, shown(6, 21), 'at 9:06 it shows 9:06 without a refresh');
  assert.equal(waits[1].ms, 60000, 'and then waits a full minute for the next one');
});
