import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, js } from './source.mjs';
import { table } from '../sound.js';
import { boot, node } from './boot.mjs';
import { declared, rulesIn } from './css.mjs';

const API = 'https://open.spotify.com/embed/iframe-api/v1';
const URI = 'spotify:track:1OfHJnrNJABoMwbsdqW3HH';
const TRACK = 'https://open.spotify.com/track/1OfHJnrNJABoMwbsdqW3HH';

const NOTE = 'This plays from Spotify, which may set its own cookies. Tap again to play.';

const setup = () => {
  const attrs = {};
  const pill = node({ setAttribute(k, v) { attrs[k] = v; }, removeAttribute(k) { delete attrs[k]; }, dataset: { api: API, uri: URI, page: TRACK } });
  const target = node();
  const bar = node({ hidden: true, firstElementChild: target });
  const opened = [];
  const note = node({ textContent: '' });
  const env = boot({ pieces: { '.song': pill, '.song-bar': bar, '.song-note': note } });
  env.sandbox.open = (...a) => opened.push(a);
  return { ...env, pill, bar, note, target, attrs, opened };
};

const fakeApi = () => {
  const made = [];
  const calls = [];
  const heard = {};
  const controller = { addListener: (name, fn) => { (heard[name] ??= []).push(fn); }, play: () => calls.push('play'), togglePlay: () => calls.push('togglePlay') };
  return { made, calls, heard, controller, api: { createController: (el, opts, cb) => { made.push({ el, opts }); cb(controller); } } };
};

const tapped = () => {
  const env = setup();
  const fake = fakeApi();
  env.pill.fire('click');
  env.pill.fire('click');
  env.sandbox.onSpotifyIframeApiReady(fake.api);
  return { ...env, ...fake };
};

test('the song pill makes no sound of its own: the ring is gone from the sound table', () => {
  assert.ok(!table.some(([, sel]) => sel.includes('.song')), 'a row still rings over the song');
});

test('nothing from Spotify is on the page until the tap: no script, no iframe, no link', () => {
  assert.doesNotMatch(html, /<iframe|<script[^>]*spotify|(src|href|action)="[^"]*spotify/i);
  assert.doesNotMatch(js, /https?:\/\//);
  const env = setup();
  assert.equal(env.appended.length, 0);
  assert.equal(env.sandbox.onSpotifyIframeApiReady, undefined);
});

test('the pill carries the three addresses the tap needs, and the player is made for his track', () => {
  const pill = html.match(/<button class="glossy song"[^>]*>/)[0];
  assert.ok(pill.includes(`data-api="${API}"`));
  assert.ok(pill.includes(`data-uri="${URI}"`));
  assert.ok(pill.includes(`data-page="${TRACK}"`));
});

test('the pill is a toggle that starts off, and a bar waits hidden right under it', () => {
  assert.match(html, /<button class="glossy song" type="button" aria-pressed="false" data-/);
  assert.match(html, /<div class="song-bar" hidden><div><\/div><\/div>/);
});

test('the first tap only shows the Spotify note: no script, no player, nothing asked of Spotify, and the note says why', () => {
  const env = setup();
  env.pill.fire('click');
  assert.equal(env.appended.length, 0);
  assert.equal(env.sandbox.onSpotifyIframeApiReady, undefined);
  assert.equal(env.note.textContent, NOTE);
  assert.deepEqual(env.opened, []);
  assert.equal(env.attrs['aria-busy'], undefined, 'not busy: nothing is loading');
  assert.ok(html.includes('<div class="song-note" role="status" aria-live="polite"></div>'), 'an empty live region that stays in the accessibility tree');
  assert.doesNotMatch(html, /class="song-note"[^>]*(?:hidden|aria-hidden)/);
});

test('the second tap is the yes: it adds the Spotify iframe API script once, hides the note, and asks for nothing else', () => {
  const env = setup();
  env.pill.fire('click');
  env.pill.fire('click');
  assert.equal(env.note.textContent, '');
  assert.equal(env.appended.length, 1);
  assert.equal(env.appended[0].src, API);
  assert.equal(env.appended[0].async, true);
  assert.equal(env.bar.hidden, true, 'the bar is not shown until the api is ready');
});

test('when the api is ready the player is made for John\'s track, 80 tall, in the bar, then plays once it says ready', () => {
  const env = tapped();
  assert.equal(env.made.length, 1);
  assert.equal(env.made[0].el, env.target);
  assert.deepEqual({ ...env.made[0].opts }, { uri: URI, width: '100%', height: 80 });
  assert.equal(env.bar.hidden, false);
  assert.deepEqual(env.calls, [], 'no play before ready');
  for (const fn of env.heard.ready) fn();
  assert.deepEqual(env.calls, ['play']);
});

test('later taps toggle play and pause, and aria-pressed follows what the player says', () => {
  const env = tapped();
  for (const fn of env.heard.ready) fn();
  env.pill.fire('click');
  assert.deepEqual(env.calls, ['play', 'togglePlay']);
  for (const fn of env.heard.playback_update) fn({ data: { isPaused: false } });
  assert.equal(env.attrs['aria-pressed'], 'true');
  for (const fn of env.heard.playback_update) fn({ data: { isPaused: true } });
  assert.equal(env.attrs['aria-pressed'], 'false');
  assert.equal(env.appended.length, 1, 'still one script');
});

test('if the script fails, nothing opens by itself, and the next tap opens the track in a new tab with noopener, again and again', () => {
  const env = setup();
  env.pill.fire('click');
  env.pill.fire('click');
  env.appended[0].onerror?.();
  assert.deepEqual(env.opened, [], 'a failure is not a tap, so a popup blocker would stop it');
  env.pill.fire('click');
  env.pill.fire('click');
  assert.deepEqual(env.opened, [[TRACK, '_blank', 'noopener'], [TRACK, '_blank', 'noopener']]);
  assert.equal(env.appended.length, 1);
});

test('if the script loads but never calls ready, the pill is not dead: the next tap opens the track', () => {
  const env = setup();
  env.pill.fire('click');
  env.pill.fire('click');
  assert.deepEqual(env.opened, []);
  env.pill.fire('click');
  assert.deepEqual(env.opened, [[TRACK, '_blank', 'noopener']]);
  assert.equal(env.bar.hidden, true);
});

test('once the player exists, taps toggle and never open a tab', () => {
  const env = tapped();
  env.pill.fire('click');
  assert.deepEqual(env.opened, []);
});

test('the second tap never paints extra words on the pill: nothing in the css puts content on the song button', () => {
  const isPill = (sel) => sel.replace(/::?(before|after)$/, '').replace(/\[[^\]]*\]/g, '').trim() === '.song';
  const painted = rulesIn(css)
    .filter((r) => r.sels.some((s) => /::?(before|after)$/.test(s) && isPill(s)) && r.decls.content && !/^(none|''|"")$/.test(r.decls.content))
    .map((r) => `${r.sels.join()} content:${r.decls.content}`);
  assert.deepEqual(painted, [], 'words sit on top of the song button');
});

test('the song code uses no timers', () => {
  assert.doesNotMatch(js, /setTimeout|setInterval|requestAnimationFrame/);
});

test('the note keeps two lines of room while it is empty, so the page does not jump when it shows, and it is never hidden from the accessibility tree', () => {
  const note = declared('.song-note');
  assert.ok(css.includes('.song-note{flex:1 0 100%;min-height:calc(2 * round(1.4em,1px));'), 'two lines of room on a phone');
  assert.ok(css.includes('@media (min-width:34rem){.song-note{min-height:round(1.4em,1px)}}'), 'one line of room once the words fit on one line');
  assert.ok(!Object.values(declared('.song-note')).some((v) => /hidden/.test(v)));
  assert.deepEqual(declared('.song-note[hidden]'), {}, 'no hidden state: the note is a live region');
});
