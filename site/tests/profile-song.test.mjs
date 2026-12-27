import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, js } from './source.mjs';
import { table } from '../sound.js';
import { boot, node } from './boot.mjs';
import { declared, rulesIn } from './css.mjs';

const API = 'https://open.spotify.com/embed/iframe-api/v1';
const URI = 'spotify:track:1OfHJnrNJABoMwbsdqW3HH';
const TRACK = 'https://open.spotify.com/track/1OfHJnrNJABoMwbsdqW3HH';
const MJ = 'spotify:track:0TlLq3lA83rQOYtrqBqSct';

const NOTE = 'This plays from Spotify, which may set its own cookies. Tap again to play.';
const FAILED = "Spotify didn't load. Tap to try again.";

const pillFor = (uri) => {
  const attrs = {};
  const target = node();
  const bar = node({ hidden: true, firstElementChild: target });
  const note = node({ textContent: '' });
  const byline = node({ querySelector: (sel) => ({ '.song-bar': bar, '.song-note': note })[sel] ?? null });
  const pill = node({ setAttribute(k, v) { attrs[k] = v; }, removeAttribute(k) { delete attrs[k]; }, dataset: { api: API, uri, page: `https://open.spotify.com/track/${uri.split(':').pop()}` }, closest: (sel) => (sel === '.byline' ? byline : null) });
  return { pill, bar, note, target, attrs };
};

const setup = (uris = [URI]) => {
  const pills = uris.map(pillFor);
  const [first] = pills;
  const opened = [];
  const env = boot({ pieces: { '.song': first.pill, '.song-bar': first.bar, '.song-note': first.note }, lists: { '.song': pills.map((p) => p.pill) } });
  env.sandbox.open = (...a) => opened.push(a);
  return { ...env, ...first, pills, opened };
};

const fakeApi = () => {
  const made = [];
  const api = {
    createController: (el, opts, cb) => {
      const calls = [];
      const heard = {};
      made.push({ el, opts, calls, heard });
      cb({ addListener: (name, fn) => { (heard[name] ??= []).push(fn); }, play: () => calls.push('play'), pause: () => calls.push('pause'), togglePlay: () => calls.push('togglePlay') });
    },
  };
  return { made, api };
};

const say = (player, name, e) => { for (const fn of player.heard[name] ?? []) fn(e); };
const playing = { data: { isPaused: false } };
const paused = { data: { isPaused: true } };

const tapped = () => {
  const env = setup();
  const fake = fakeApi();
  env.pill.fire('click');
  env.pill.fire('click');
  env.sandbox.onSpotifyIframeApiReady(fake.api);
  return { ...env, ...fake, player: fake.made[0] };
};

test('the song pill makes no sound of its own: the ring is gone from the sound table', () => {
  assert.ok(!table.some(([, sel]) => sel.includes('.song')), 'a row still rings over the song');
});

test('nothing from Spotify is on the page until the tap: no script, no iframe, no link', () => {
  assert.doesNotMatch(html, /<iframe|<script[^>]*spotify|(src|href|action)="[^"]*spotify/i);
  assert.doesNotMatch(js, /https?:\/\//);
  const env = setup([URI, MJ]);
  assert.equal(env.appended.length, 0);
  assert.equal(env.sandbox.onSpotifyIframeApiReady, undefined);
});

test('the pill carries the three addresses the tap needs, and the player is made for his track', () => {
  const pill = html.match(/<button class="drawn song"[^>]*>/)[0];
  assert.ok(pill.includes(`data-api="${API}"`));
  assert.ok(pill.includes(`data-uri="${URI}"`));
  assert.ok(pill.includes(`data-page="${TRACK}"`));
});

test('the pill is a toggle that starts off, and a bar waits hidden right under it', () => {
  assert.match(html, /<button class="drawn song" type="button" aria-pressed="false" data-/);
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

test('the second tap is the yes: it adds the Spotify iframe API script once, says it is loading, and asks for nothing else', () => {
  const env = setup();
  env.pill.fire('click');
  env.pill.fire('click');
  assert.equal(env.note.textContent, 'Loading the song...', 'it says so while Spotify loads');
  assert.equal(env.appended.length, 1);
  assert.equal(env.appended[0].src, API);
  assert.equal(env.appended[0].async, true);
  assert.equal(env.attrs['aria-busy'], 'true');
  assert.equal(env.bar.hidden, true, 'the bar is not shown until the api is ready');
});

test('when the api is ready the player is made for John\'s track, 80 tall, in the bar, then plays once it says ready', () => {
  const env = tapped();
  assert.equal(env.made.length, 1);
  assert.equal(env.player.el, env.target);
  assert.deepEqual({ ...env.player.opts }, { uri: URI, width: '100%', height: 80 });
  assert.equal(env.bar.hidden, false);
  assert.deepEqual(env.player.calls, [], 'no play before ready');
  say(env.player, 'ready');
  assert.deepEqual(env.player.calls, ['play']);
  assert.equal(env.note.textContent, '', 'the loading words leave when the player is here');
  assert.equal(env.attrs['aria-busy'], undefined);
});

test('later taps toggle play and pause, and aria-pressed follows what the player says', () => {
  const env = tapped();
  say(env.player, 'ready');
  env.pill.fire('click');
  assert.deepEqual(env.player.calls, ['play', 'togglePlay']);
  say(env.player, 'playback_update', playing);
  assert.equal(env.attrs['aria-pressed'], 'true');
  say(env.player, 'playback_update', paused);
  assert.equal(env.attrs['aria-pressed'], 'false');
  assert.equal(env.appended.length, 1, 'still one script');
});

test('a tap while Spotify is still loading does nothing harmful: still busy, still one script, no tab', () => {
  const env = setup();
  env.pill.fire('click');
  env.pill.fire('click');
  env.pill.fire('click');
  env.pill.fire('click');
  assert.equal(env.attrs['aria-busy'], 'true');
  assert.equal(env.appended.length, 1);
  assert.deepEqual(env.opened, []);
  assert.equal(env.bar.hidden, true);
});

test('if the script fails, the pill says so in its own note and the next tap loads the script again', () => {
  const env = setup();
  env.pill.fire('click');
  env.pill.fire('click');
  env.appended[0].fire('error');
  assert.equal(env.note.textContent, FAILED);
  assert.equal(env.attrs['aria-busy'], undefined, 'not busy: nothing is loading now');
  env.pill.fire('click');
  assert.equal(env.note.textContent, 'Loading the song...');
  assert.equal(env.attrs['aria-busy'], 'true');
  assert.equal(env.appended.length, 2, 'a fresh script for the retry');
  assert.equal(env.appended[1].src, API);
  const fake = fakeApi();
  env.sandbox.onSpotifyIframeApiReady(fake.api);
  assert.equal(fake.made.length, 1, 'the retry gets its player');
  assert.equal(fake.made[0].opts.uri, URI);
});

test('no tap ever opens Spotify in a tab: not before, not while loading, not after a failed script, not with a player', () => {
  const env = setup([URI, MJ]);
  const [john, mj] = env.pills;
  for (let i = 0; i < 4; i++) john.pill.fire('click');
  env.appended[0].fire('error');
  for (let i = 0; i < 3; i++) john.pill.fire('click');
  mj.pill.fire('click');
  env.appended.at(-1).fire('error');
  john.pill.fire('click');
  mj.pill.fire('click');
  const fake = fakeApi();
  env.sandbox.onSpotifyIframeApiReady(fake.api);
  for (const p of fake.made) say(p, 'ready');
  john.pill.fire('click');
  mj.pill.fire('click');
  assert.deepEqual(env.opened, []);
});

test('two pills each get their own player, with their own track, in their own bar, from one script', () => {
  const env = setup([URI, MJ]);
  const [john, mj] = env.pills;
  john.pill.fire('click');
  john.pill.fire('click');
  mj.pill.fire('click');
  assert.equal(env.appended.length, 1, 'one script for the page');
  assert.equal(mj.attrs['aria-busy'], 'true');
  const fake = fakeApi();
  env.sandbox.onSpotifyIframeApiReady(fake.api);
  assert.deepEqual(fake.made.map((p) => [p.el, p.opts.uri]), [[john.target, URI], [mj.target, MJ]]);
  assert.equal(john.bar.hidden, false);
  assert.equal(mj.bar.hidden, false);
});

test('a pill tapped after Spotify is ready makes its player right away, with no new script', () => {
  const env = setup([URI, MJ]);
  const [john, mj] = env.pills;
  john.pill.fire('click');
  john.pill.fire('click');
  const fake = fakeApi();
  env.sandbox.onSpotifyIframeApiReady(fake.api);
  assert.equal(fake.made.length, 1);
  assert.equal(mj.bar.hidden, true);
  mj.pill.fire('click');
  assert.equal(env.appended.length, 1);
  assert.equal(fake.made.length, 2);
  assert.equal(fake.made[1].el, mj.target);
  assert.equal(fake.made[1].opts.uri, MJ);
  assert.equal(mj.bar.hidden, false);
  mj.pill.fire('click');
  assert.equal(fake.made.length, 2, 'one player per pill');
});

test('a first tap on each song shows the Spotify note and loads nothing while Spotify is not here yet, and only a second tap on a song loads it', () => {
  for (const order of [[0, 1], [1, 0]]) {
    const env = setup([URI, MJ]);
    const songs = order.map((i) => env.pills[i]);
    for (const { pill, note, bar, attrs } of songs) {
      assert.equal(note.textContent, '', 'its own note is empty until its own tap');
      pill.fire('click');
      assert.equal(note.textContent, NOTE);
      assert.equal(env.appended.length, 0, 'no script');
      assert.equal(env.sandbox.onSpotifyIframeApiReady, undefined, 'nothing waits for Spotify');
      assert.equal(bar.hidden, true);
      assert.equal(attrs['aria-busy'], undefined, 'not busy: nothing is loading');
    }
    const last = songs[1];
    last.pill.fire('click');
    assert.equal(last.note.textContent, 'Loading the song...');
    assert.equal(last.attrs['aria-busy'], 'true');
    assert.equal(env.appended.length, 1);
    assert.equal(env.appended[0].src, API);
    assert.equal(songs[0].attrs['aria-busy'], undefined, 'the other song was never asked for');
  }
});

test('starting one pill\'s song pauses the other pill\'s song if it is playing', () => {
  const env = setup([URI, MJ]);
  const [john, mj] = env.pills;
  john.pill.fire('click');
  john.pill.fire('click');
  mj.pill.fire('click');
  const fake = fakeApi();
  env.sandbox.onSpotifyIframeApiReady(fake.api);
  const [johnPlayer, mjPlayer] = fake.made;
  say(johnPlayer, 'ready');
  say(johnPlayer, 'playback_update', playing);
  assert.deepEqual(mjPlayer.calls, [], 'nothing to pause: his song was not playing');
  say(mjPlayer, 'ready');
  say(mjPlayer, 'playback_update', playing);
  assert.deepEqual(johnPlayer.calls, ['play', 'pause']);
  say(johnPlayer, 'playback_update', paused);
  assert.equal(john.attrs['aria-pressed'], 'false');
  assert.equal(mj.attrs['aria-pressed'], 'true');
  say(johnPlayer, 'playback_update', playing);
  assert.deepEqual(mjPlayer.calls, ['play', 'pause']);
});

test('the second tap never paints extra words on the pill: nothing in the css puts content on the song button', () => {
  const isPill = (sel) => ['.song', '.drawn', '.drawn.song'].includes(sel.replace(/::?(before|after)$/, '').replace(/\[[^\]]*\]/g, '').trim());
  const painted = rulesIn(css)
    .filter((r) => r.sels.some((s) => /::?(before|after)$/.test(s) && isPill(s)) && r.decls.content && !/^(none|''|"")$/.test(r.decls.content))
    .map((r) => `${r.sels.join()} content:${r.decls.content}`);
  assert.deepEqual(painted, [], 'words sit on top of the song button');
});

test('the song code uses no timers', () => {
  assert.doesNotMatch(js, /setTimeout|setInterval|requestAnimationFrame/);
});

test('the note keeps two lines of room while it is empty, so the page does not jump when it shows, and it is never hidden from the accessibility tree', () => {
  assert.ok(css.includes('.song-note{flex:1 0 100%;min-height:calc(2 * round(1.4em,1px));'), 'two lines of room on a phone');
  assert.ok(css.includes('@media (min-width:34rem){.song-note{min-height:round(1.4em,1px)}}'), 'one line of room once the words fit on one line');
  assert.ok(!Object.values(declared('.song-note')).some((v) => /hidden/.test(v)));
  assert.deepEqual(declared('.song-note[hidden]'), {}, 'no hidden state: the note is a live region');
});
