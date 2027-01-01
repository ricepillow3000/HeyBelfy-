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
  assert.equal(lede, "On bad days, your friends can still reach you. Belfy will float around your home to cheer you up. When a friend sends a digital fish by phone, your Belfy will float over to say hi. We're building her. We'll email when she can float.");
  assert.ok(lede.split(' ').length <= 46, 'John 2026-12-27: users scan, they do not read');
});

test('John 2026-12-27: the page tells the whole pitch in order, with what is real right after the fix: problem, fix, so far, who, ask', () => {
  const at = ['problem', 'fix', 'so-far', 'who', 'ask'].map((id) => html.indexOf(`class="window-bar" id="${id}"`));
  assert.ok(at.every((place) => place > 0), `a part is missing: ${at}`);
  assert.deepEqual(at, [...at].sort((a, b) => a - b));
  for (const id of ['problem', 'fix', 'so-far', 'who', 'ask']) assert.match(html, new RegExp(`class="[^"]*task[^"]*"[^>]*href="#${id}"`), `no start menu link for ${id}`);
});

test('John 2026-12-27, "when i am down i isolate myself": the problem starts with his bad day, not with the product, and blames nobody for talking to a chatbot', () => {
  const problem = windowOf('problem');
  assert.match(problem, /<h3>it&#39;s late and something&#39;s on your mind<\/h3>/);
  assert.match(problem, /<h2 id="meet-title">on bad days, it&#39;s easy to pull away<\/h2>/);
  assert.match(problem, /<p>a chatbot can listen\. but your friends still don&#39;t know\.<\/p>/);
  assert.match(problem, /<img class="label" src="img\/bad-day\.svg"[^>]* alt="bad day"><img class="person" src="img\/at-laptop\.webp"/, 'someone alone at a laptop, under his drawn words');
  const chat = problem.match(/<dl class="chat" aria-label="(a made-up chat[^"]*)">([\s\S]*?)<\/dl>/);
  assert.deepEqual([...chat[2].matchAll(/<dt>(.*?)<\/dt><dd>(.*?)<\/dd>/g)].map((m) => words(`${m[1]} ${m[2]}`)), ['duncan: rough day', "chatbot: i'm here for you", "nikolai hasn't heard yet", "penelope hasn't heard yet"]);
  assert.doesNotMatch(words(problem), /belfy|studies|addict|should/i);
  assert.doesNotMatch(html, /come over/i, 'John: it should never come over in the first place');
  assert.doesNotMatch(words(html), /8 in 10|your phone gets to you first|moved away/);
});

test('John 2026-12-27: the fix is three pictures in order, each with its own number and words, about staying close to people you love. it never claims to work yet', () => {
  const fix = windowOf('fix');
  assert.match(fix, /<h3>a gentle seal, no pressure<\/h3>/);
  assert.match(fix, /<h2 id="far-title">stay close to the people you love<\/h2>/);
  assert.match(fix, /<p class="soon">belfy can&#39;t do this yet\.<\/p>\s*<\/div>\s*<ol class="visit">/, 'the honest line comes before the pictures');
  assert.match(fix, /<p>even when you don&#39;t feel like talking\.<\/p>/);
  const steps = [...fix.match(/<ol class="visit">([\s\S]*?)<\/ol>/)[1].matchAll(/<li>([\s\S]*?)<\/li>/g)].map((m) => m[1]);
  assert.deepEqual(steps.map((step) => words(step.match(/<p>([^<]+)<\/p>$/)[1])), ['penelope misses duncan, so she sends belfy a fish from her phone', 'belfy floats over to say hi to duncan', "duncan sends a hi back when he's ready"], 'John: all one plain font, no bold');
  assert.deepEqual(steps.map((step) => ['penelope', 'phone', 'at-drums', 'fish', 'phone-blank', 'note'].filter((name) => step.includes(`src="img/${name}.webp"`))), [['penelope', 'phone'], ['at-drums', 'fish'], ['phone-blank', 'note']], 'each picture shows only its own step');
  assert.match(steps[0], /<button class="phone" type="button" aria-label="send belfy a fish"><img src="img\/phone\.webp"[^>]*><span>send<\/span><\/button>/);
  assert.equal(fix.split('class="belfy-px"').length, 2, 'one Belfy, at duncan\'s home, so nobody wonders which one is talking');
});

test('John 2026-12-27: the note is a phone notification from belfy, in the last picture only. John 2026-12-28: mix the drums back in, as "duncan is playing drums!", and never say hi back twice', () => {
  const fix = windowOf('fix');
  assert.equal(fix.split('class="reply"').length, 2);
  assert.match(fix, /<img class="near"[^>]*><div class="reply"><img src="img\/note\.webp"[^>]*><img src="img\/belfy-crayon\.webp"[^>]*alt="a note:"[^>]*><span>duncan is playing drums!<\/span><\/div>/);
  assert.doesNotMatch(words(html) + [...html.matchAll(/aria-label="([^"]*)"/g)].join(), /sleeping/i);
});

test('John 2026-12-27, "your pick and the other choice is both correct": the friends part comes first, then a title says the rooms are her normal days, and it says would because she is not built yet', () => {
  const title = html.indexOf('<h2 class="days-title">what she&#39;d do on normal days</h2>');
  assert.ok(title > html.indexOf('id="so-far"') && title < html.indexOf('id="alarm"'), 'the title sits right above the rooms');
});

test('no other product is named or hinted at anywhere on the page', () => {
  assert.doesNotMatch(html.replace(/<svg[\s\S]*?<\/svg>/g, ''), /tamagotchi|virtual pet|\bfinch\b|chatgpt|openai|replika|character\.ai|\bclaude\b|gemini|\balexa\b|\bsiri\b/i);
});

test('John 2026-12-27: too many words, so each window says one thing in a line or two and the pictures do the rest', () => {
  const most = { problem: 14, fix: 62, mornings: 14, who: 34, 'so-far': 31, ask: 12 };
  for (const [id, limit] of Object.entries(most)) {
    const said = [...windowOf(id).split('</section>')[0].matchAll(/<(p|li)\b[^>]*>([\s\S]*?)<\/\1>/g)].map((m) => words(m[2])).join(' ').split(' ').filter((w) => /\w/.test(w));
    assert.ok(said.length <= limit, `${id} has ${said.length} words, ${limit} at most: ${said.join(' ')}`);
  }
});

test('John 2026-12-27: so far is three short lines, what works, what she is learning and what is next, and nothing bigger than the truth', () => {
  const lines = [...windowOf('so-far').matchAll(/<li>([\s\S]*?)<\/li>/g)].map((m) => words(m[1]));
  assert.deepEqual(lines, ['works now: she beeps when a hand comes close.', 'learning: floating in a simulator.', 'next: her first float.']);
});

test('John 2026-12-23: she never talks, so no speech bubble sits over her anywhere', () => {
  assert.doesNotMatch(html + css + read('app.js'), /noise|belfy-hum|hum-hint|bubble-pop/);
  assert.doesNotMatch(words(html), /psst|welcome home!|up here~|found me!/);
  assert.match(html, /<p class="sr status" role="status">mood: <strong class="mood">/);
});

const PLACES = ['good', 'bad', 'good', 'bed', 'desk', 'door', 'shelf', 'ask'];
test('John 2026-12-23, both his own drawings since 2026-12-27: the big Belfy shows once, at the top, and every other room has only the small one', () => {
  assert.equal(html.match(/class="win-logo"/g).length, 1);
  assert.equal(html.match(/class="logo-body"/g).length, 1);
  assert.ok(html.indexOf('class="win-logo"') < html.indexOf('id="problem"'));
  const big = html.match(/<span class="logo-body">\s*<svg[^>]*viewBox="([^"]+)"/)[1];
  assert.equal(html.split(`viewBox="${big}"`).length - 1, 1, 'her big drawing is on the page twice');
  assert.doesNotMatch(read('app.js'), /belfy\.riv/, 'no script paints a second big one');
  const rooms = html.match(/<div class="place"[\s\S]*?<\/div>/g);
  assert.equal(rooms.length, 7);
  for (const room of rooms.filter((r) => !r.includes('place-good.webp'))) {
    assert.equal(room.match(/<button class="belfy-px" type="button" aria-label="[^"]+"><img src="img\/belfy-(?:small\.svg|crayon\.webp)"/g)?.length, 1);
    assert.doesNotMatch(room, /<svg|<canvas|win-logo|logo-body/);
  }
});

test('John 2026-12-23: every room is its own photo, no two alike, and each maker is credited', () => {
  const rooms = [...html.matchAll(/<div class="place"[^>]*><img class="room" src="img\/place-(\w+)\.webp"/g)].map(([, name]) => name);
  assert.deepEqual([...rooms, 'ask'], PLACES);
  assert.match(css, /\.tile-ask \.tile-body\{[^}]*url\(img\/place-ask\.webp\)/);
  const photos = ['room', ...new Set(PLACES.map((name) => `place-${name}`))].map((name) => [name, fs.readFileSync(new URL(`img/${name}.webp`, site))]);
  assert.equal(new Set(photos.map(([, photo]) => photo.toString('base64'))).size, photos.length, 'two rooms share one photo');
  for (const [name, photo] of photos) assert.ok(photo.length < 70_000, `${name}.webp is ${photo.length} bytes`);
  const licences = html.slice(html.indexOf('class="licences"'));
  for (const name of PLACES) assert.match(licences, new RegExp(`data-photo="${name}"`), `no credit for place-${name}`);
});

test('every number and study on the page links to where it came from, by the names of the people who did it', () => {
  const link = '<a href="https://www.eurekalert.org/news-releases/1116193" target="_blank" rel="noopener" aria-label="Hill and others, 2026 (opens in a new tab)">Hill and others, 2026</a>';
  assert.ok(windowOf('who').includes(`<p>54% of about 65,000 college students asked were lonely (${link}).</p>`));
  assert.equal(words(html.slice(html.indexOf('<body'))).match(/\d+(?:\.\d+)?%/g).length, 1, 'one number, so one source');
  assert.doesNotMatch(words(html), /studies show|research shows|experts say/i);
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

test('John 2026-12-23, and John 2026-12-30: the alarm words only promise what the window does, that she cannot do it yet comes first, and nobody can pick a time here', () => {
  assert.match(words(windowOf('mornings')), /she can't do this yet\.[\s\S]*no off button on your phone\. tap belfy's head\.[\s\S]*ring the alarm/);
  assert.doesNotMatch(words(html), /pick a time/);
});

test('John 2026-12-27, "the reason why i made this": who it is for tells his own story, never says she fixes a bad day, and says what is not built yet', () => {
  const words = windowOf('who').replace(/^[\s\S]*?<h2/, '<h2').replace(/<[^>]+>/g, ' ').replace(/&#39;/g, "'").replace(/\s+/g, ' ');
  assert.match(words, /anyone who has bad days sometimes/);
  assert.match(words, /without bad, good could never exist\. belfy would make the bad easier\./);
  assert.match(words, /would make the bad easier\. john/);
  assert.doesNotMatch(words, /like mine|one day, friends/, 'the problem and the fix show those two now');
});

test('John 2026-12-27: the page never says the same thing twice, each of these is said once', () => {
  const said = html.slice(html.indexOf('<body')).replace(/<[^>]+>/g, '').replace(/&#39;/g, "'").toLowerCase();
  for (const line of ['pull away', 'people you love', 'you company', "we're building her", 'can still reach you']) assert.equal(said.split(line).length - 1, 1, line);
});

test('John 2026-12-27, "its not an emoji": the fish is never called an emoji', () => assert.doesNotMatch(html, /emoji/i));

test('John 2026-12-27, "it looks too bloated": the picture holds only the seal and the clock, no snapshot on top', () => {
  assert.doesNotMatch(html, /class="proof"|first-parts-small/);
});

test('John 2026-12-27, "sounds like were watching them": no words on the page say belfy checks on people', () => {
  assert.doesNotMatch(html, /\bcheck(s|ed|ing)?( up)? on (you|him|her|them|duncan|penelope)\b/i, 'say she comes to say hi');
});

test('John 2026-12-28, "Add it": the so far window answers the camera question honestly', () => {
  assert.match(words(windowOf('so-far')), /no camera on her today\. if we add one, we'll tell you first\./);
});
