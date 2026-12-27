import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { execFileSync } from 'node:child_process';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';

const site = new URL('../', import.meta.url);
const read = (path) => fs.readFileSync(new URL(path, site), 'utf8');
const html = read('index.html');
const css = read('style.css');
const words = (part) => part.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<img[^>]*\salt="([^"]*)"[^>]*>/g, ' $1 ').replace(/<[^>]+>/g, ' ').replace(/&#39;/g, "'").replace(/\s+/g, ' ').trim();
const windowOf = (id) => {
  const from = html.indexOf(`class="window-bar" id="${id}"`);
  assert.ok(from > 0, `no "${id}" window`);
  const next = html.indexOf('class="window-bar"', from + 1);
  return html.slice(from, next < 0 ? undefined : next);
};

test('John 2026-12-23: the first lines say what Belfy is, what she does and what to do next', () => {
  const lede = words(html.match(/<p class="lede">[\s\S]*?<\/p>/)[0]);
  assert.equal(lede, "We're building a little robot seal who floats around your room and keeps you company. She's not out yet. Join and we'll email you when she is.");
});

test('John 2026-12-27: the page tells the whole pitch in order, with what is real right after the fix: problem, fix, so far, who, ask', () => {
  const at = ['problem', 'fix', 'so-far', 'who', 'ask'].map((id) => html.indexOf(`class="window-bar" id="${id}"`));
  assert.ok(at.every((place) => place > 0), `a part is missing: ${at}`);
  assert.deepEqual(at, [...at].sort((a, b) => a - b));
  for (const id of ['problem', 'fix', 'so-far', 'who', 'ask']) assert.match(html, new RegExp(`class="[^"]*task[^"]*"[^>]*href="#${id}"`), `no start menu link for ${id}`);
});

test('John 2026-12-23: the problem and the fix tell one story, a good day and a bad day, and it never claims to work yet', () => {
  const problem = words(windowOf('problem'));
  assert.match(problem, /good day or bad day, nobody's around/);
  assert.match(problem, /friendships fade less when people keep reaching out/);
  assert.match(problem, /you: best day ever, i got the job!![\s\S]*you: worst day ever/);
  assert.match(windowOf('problem'), /aria-label="a made-up chat/);
  const fix = words(windowOf('fix'));
  assert.match(fix, /same two days, with belfy around/);
  assert.match(fix, /she'd float up on good days and stay close on bad ones\./);
  assert.match(fix, /good day bad day/);
  assert.match(fix, /she can't do this yet\. we're building her\./);
  assert.doesNotMatch(words(html), /8 in 10|your phone gets to you first/);
});

test('John 2026-12-27: too many words, so each window says one thing in a line or two and the pictures do the rest', () => {
  const most = { problem: 14, fix: 20, mornings: 14, who: 34, 'so-far': 20, ask: 12 };
  for (const [id, limit] of Object.entries(most)) {
    const said = [...windowOf(id).split('</section>')[0].matchAll(/<(p|li)\b[^>]*>([\s\S]*?)<\/\1>/g)].map((m) => words(m[2])).join(' ').split(' ').filter((w) => /\w/.test(w));
    assert.ok(said.length <= limit, `${id} has ${said.length} words, ${limit} at most: ${said.join(' ')}`);
  }
});

test('John 2026-12-27: so far is three short lines, what works, what she is learning and what is next, and nothing bigger than the truth', () => {
  const lines = [...windowOf('so-far').matchAll(/<li>([\s\S]*?)<\/li>/g)].map((m) => words(m[1]));
  assert.deepEqual(lines, ['works now: she beeps when a hand comes close.', 'learning: flying in a simulator.', 'next: her first float.']);
});

test('John 2026-12-23: she never talks, so no speech bubble sits over her anywhere', () => {
  assert.doesNotMatch(html + css + read('app.js'), /noise|belfy-hum|hum-hint|bubble-pop/);
  assert.doesNotMatch(words(html), /psst|welcome home!|up here~|found me!/);
  assert.match(html, /<p class="sr status" role="status">mood: <strong class="mood">/);
});

const PLACES = ['good', 'bad', 'bed', 'desk', 'door', 'shelf', 'ask'];
test('John 2026-12-23, both his own drawings since 2026-12-27: the big Belfy shows once, at the top, and every other room has only the small one', () => {
  assert.equal(html.match(/class="win-logo"/g).length, 1);
  assert.equal(html.match(/class="logo-body"/g).length, 1);
  assert.ok(html.indexOf('class="win-logo"') < html.indexOf('id="problem"'));
  const big = html.match(/<span class="logo-body">\s*<svg[^>]*viewBox="([^"]+)"/)[1];
  assert.equal(html.split(`viewBox="${big}"`).length - 1, 1, 'her big drawing is on the page twice');
  assert.doesNotMatch(read('app.js'), /belfy\.riv/, 'no script paints a second big one');
  const rooms = html.match(/<div class="place"[\s\S]*?<\/div>/g);
  assert.equal(rooms.length, 6);
  for (const room of rooms) {
    assert.equal(room.match(/<button class="belfy-px" type="button" aria-label="[^"]+"><img src="img\/belfy-small\.svg"/g)?.length, 1);
    assert.doesNotMatch(room, /<svg|<canvas|win-logo|logo-body/);
  }
});

test('John 2026-12-23: every room is its own photo, no two alike, and each maker is credited', () => {
  const rooms = [...html.matchAll(/<div class="place"[^>]*><img class="room" src="img\/place-(\w+)\.webp"/g)].map(([, name]) => name);
  assert.deepEqual([...rooms, 'ask'], PLACES);
  assert.match(css, /\.tile-ask \.tile-body\{[^}]*url\(img\/place-ask\.webp\)/);
  const photos = ['room', ...PLACES.map((name) => `place-${name}`)].map((name) => [name, fs.readFileSync(new URL(`img/${name}.webp`, site))]);
  assert.equal(new Set(photos.map(([, photo]) => photo.toString('base64'))).size, photos.length, 'two rooms share one photo');
  for (const [name, photo] of photos) assert.ok(photo.length < 70_000, `${name}.webp is ${photo.length} bytes`);
  const licences = html.slice(html.indexOf('class="licences"'));
  for (const name of PLACES) assert.match(licences, new RegExp(`data-photo="${name}"`), `no credit for place-${name}`);
});

test('every number and study on the page links to where it came from', () => {
  assert.match(windowOf('problem'), /friendships fade less when people keep reaching out[\s\S]*href="https:\/\/pmc\.ncbi\.nlm\.nih\.gov\/articles\/PMC4626528\/"/);
});

test('John 2026-12-23: a real empty room sits behind Belfy, with its maker credited', () => {
  assert.match(css, /\.welcome-page::before\{[^}]*url\(img\/room\.webp\)/);
  assert.ok(fs.statSync(new URL('img/room.webp', site)).size < 60_000);
  const licences = html.slice(html.indexOf('class="licences"'));
  assert.match(licences, /365_Bloor_St\._E\._Liminal_space\.jpg[\s\S]*Gary J\. Wood[\s\S]*by-sa\/2\.0/);
});

test('John 2026-12-23: she belongs in the room, with a shadow on the floor; John 2026-12-27: flat colour inside his lines, no glass shading left', () => {
  assert.doesNotMatch(html.match(/<span class="logo-body">[\s\S]*?<\/svg>/)[0], /Gradient|stop-opacity|<filter/);
  assert.match(css, /\.stage::before\{[^}]*radial-gradient/);
});

test('John 2026-12-23: the toy phone is a time machine now, and it still says when you joined', () => {
  assert.match(html, /<button class="time-machine"[^>]*aria-pressed="false"[^>]*aria-label="Time machine: press to see when you joined"/);
  assert.doesNotMatch(html + css + read('app.js') + read('sound.js'), /nokia/i);
});

test('John 2026-12-23: cozy, not bright pink: no loud pink anywhere in the styles', () => {
  const loud = [...css.matchAll(/#([0-9a-f]{6})\b/gi)].map(([, hex]) => hex).filter((hex) => {
    const [r, g, b] = [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16));
    return r > 220 && b > 120 && g < 130;
  });
  assert.deepEqual(loud, []);
});

test('every scene inside room.riv is one the page plays, so nobody downloads a drawing they never see', () => {
  const app = read('app.js');
  const file = fs.readFileSync(new URL('rive/room.riv', site), 'latin1');
  const packed = [...read('../rive/room/build.mjs').matchAll(/riv\.artboard\(\{ name: '(\w+)'/g)].map(([, name]) => name).filter((name) => file.includes(name));
  assert.ok(packed.includes('TimeMachine'), 'the time machine still moves');
  assert.deepEqual(packed.filter((name) => !app.includes(`artboard: '${name}'`)), [], 'cut these scenes from rive/room/build.mjs and build room.riv again');
});

test('room.riv and the still time machine are exactly what their builder makes', () => {
  const bytes = (file) => fs.readFileSync(file, 'latin1');
  const folder = fs.mkdtempSync(join(tmpdir(), 'belfy-rive-'));
  execFileSync(process.execPath, [fileURLToPath(new URL('../rive/room/build.mjs', site)), folder]);
  assert.ok(bytes(join(folder, 'room.riv')) === bytes(new URL('rive/room.riv', site)), 'rive/room.riv is not what build.mjs makes');
  assert.equal(bytes(new URL('img/time-machine.svg', site)).replaceAll('\r\n', '\n'), bytes(join(folder, 'time-machine.svg')));
  fs.rmSync(folder, { recursive: true });
});

test('John 2026-12-23: the alarm words only promise what the button does, and nobody can pick a time here', () => {
  assert.match(words(windowOf('mornings')), /ring it to hear her hum[\s\S]*ring the alarm/);
  assert.doesNotMatch(words(html), /pick a time/);
});

test('John 2026-12-27, "the reason why i made this": who it is for tells his own story, never says she fixes a bad day, and says what is not built yet', () => {
  const words = windowOf('who').replace(/^[\s\S]*?<h2/, '<h2').replace(/<[^>]+>/g, ' ').replace(/&#39;/g, "'").replace(/\s+/g, ' ');
  assert.match(words, /like mine\. when i'm down, i pull away\./);
  assert.match(words, /without bad, good could never exist\. belfy would make the bad easier\./);
  assert.match(words, /one day, friends could check in, no pressure, just to show they care\. john/);
});
