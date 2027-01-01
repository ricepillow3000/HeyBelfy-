import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css, motion } from './source.mjs';
import { declared, keyframes } from './css.mjs';
import { boot, node } from './boot.mjs';
import { at, moves, parts } from './alarm-room.mjs';

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const PAGES = ['index.html', 'privacy.html', 'terms.html', 'confirm.html'];
const ART = ['wordmark.svg', 'join-round.svg', 'join-square.svg', 'google-box.svg', 'favicon.svg', 'belfy-small.svg', 'read-notes.svg', 'nav-does.svg', 'nav-notes.svg', 'ring-alarm.svg', 'bad-day.svg', 'song.svg', 'play.svg', 'clock.svg', 'clock-fill.svg', 'wave-left.svg', 'wave-right.svg', 'privacy.svg', 'terms.svg', 'licences.svg'];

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

test('John 2026-12-27: two joins on the page, his round one on the form and his rectangle one on the ask, one more waits inside the updates pop-up, and each says its name out loud', () => {
  const ask = /^<a class="drawn" href="#email"><img src="img\/join-square\.svg" width="\d+" height="\d+" alt="join the waitlist"><\/a>$/;
  const joins = [...html.matchAll(/<(button|a) class="[^"]*"[^>]*>(?:(?!<\/\1>)[\s\S])*join(?:(?!<\/\1>)[\s\S])*<\/\1>/g)].map((m) => m[0]);
  assert.equal(joins.length, 3);
  assert.match(joins[0], /^<button class="drawn" type="submit"><img src="img\/join-round\.svg" width="\d+" height="\d+" alt="join the waitlist"><\/button>$/);
  assert.match(joins[1], ask);
  assert.match(joins[2], ask);
  assert.ok(html.indexOf(joins[1]) > html.indexOf('tile-ask'));
  assert.ok(html.lastIndexOf(joins[2]) > html.indexOf('<dialog class="window photo gallery"'));
});

test('John 2026-12-27: the bad day label in the problem window is his drawing, and a screen reader still hears the words', () => {
  assert.equal(html.match(/<img class="label" src="img\/bad-day\.svg" width="\d+" height="\d+" alt="bad day">/g)?.length, 1);
  const label = declared('.label');
  for (const gone of ['background', 'box-shadow', 'padding']) assert.equal(label[gone], undefined, 'his box is the only box');
});

test('John 2026-12-27: ring the alarm is a drawn button too', () => {
  assert.match(html, /<button class="drawn ring-btn" type="button"><img src="img\/ring-alarm\.svg" width="\d+" height="\d+" alt="ring the alarm"><\/button>/);
});

test('John 2026-12-27, "a colored crayon in look": the switch is his crayon box, knob, sun, moon and words, and the knob slides over whichever one is on', () => {
  const all = html.match(/<button class="mode-switch"[\s\S]*?<\/button>/)[0];
  assert.match(all, /aria-label="dark mode" hidden>/);
  assert.deepEqual([...all.matchAll(/<img class="([\w-]+)" src="img\/([\w-]+)\.webp" width="\d+" height="\d+" alt="">/g)].map((m) => m.slice(1)), [['sun', 'switch-sun'], ['to-dark', 'switch-dark'], ['to-light', 'switch-light'], ['moon', 'switch-moon']]);
  assert.doesNotMatch(all, /<svg|<span/);
  assert.match(declared('.mode-switch').background, /url\(img\/switch-box\.webp\)/);
  assert.match(declared('.mode-switch::before').background, /url\(img\/switch-knob\.webp\)/);
  assert.notEqual(declared('[data-mode=dark] .mode-switch::before').translate, undefined);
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
  assert.equal([...html.matchAll(/<button class="belfy-px"[^>]*><img src="img\/belfy-small\.svg" width="\d+" height="\d+" alt="" decoding="async"><\/button>/g)].length, 4);
  const visit = html.match(/<ol class="visit">[\s\S]*?<\/ol>/)[0];
  assert.equal([...visit.matchAll(/<button class="belfy-px"[^>]*><img src="img\/belfy-crayon\.webp" width="\d+" height="\d+" alt="" decoding="async"><\/button>/g)].length, 1, 'John: do the exact same for the seal too, so the one in the fix is coloured in crayon');
  assert.match(html, /<img class="px-seal" src="img\/belfy-small\.svg"/);
  assert.doesNotMatch(html + css, /belfy-pixel/);
  assert.doesNotMatch(read('app.js'), /artboard: '(Belfy|Seal)'|sea\.riv/);
  assert.doesNotMatch(declared('.belfy-px img')['image-rendering'] ?? '', /pixelated/);
});

test('John 2026-12-27: read our notes is in his own handwriting, still a real link with real words', () => {
  assert.match(html, /<a class="drawn drawn-notes" href="#founder"><img src="img\/read-notes\.svg" width="\d+" height="\d+" alt="read our notes"><\/a>/);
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

test('John 2026-12-27, "replace the alarm with this design, but make sure it works" and "make it look like all our other button designs": his clock and his two waves in the same clean pen and flat colour as the buttons, his box turns pink inside his lines when it rings, and the waves still beep (John 2026-12-30: his 7:00 sits on the screen of the phone he drew)', () => {
  const row = html.match(/<div class="clock-row">[\s\S]*?<\/div>/)[0];
  assert.deepEqual([...row.matchAll(/src="img\/([\w-]+\.\w+)"/g)].map((m) => m[1]), ['wave-left.svg', 'phone-blank.webp', 'clock.svg', 'wave-right.svg']);
  assert.doesNotMatch(row, /<svg|>[^<]*7:00/, 'the time is his drawing, never typed');
  const gaps = (name) => read(`img/${name}.svg`).split('M').length;
  assert.ok(gaps('clock') > 45 && gaps('wave-left') > 8, 'John 2026-12-28: make the 7am look like mine, with his scribbles inside the letters, not solid black');
  for (const name of ['clock', 'wave-left', 'wave-right']) assert.match(read(`img/${name}.svg`), /^<svg[^>]*><path fill="#38415F"/, 'John 2026-12-28: make sure the 7am is readable, so a solid shape sits behind his scribbles');
  const loud = parts.flatMap((n) => moves(n, at(1440, { alarm: 'ringing' })).map((m) => m.name)).filter((name) => name !== 'bob');
  assert.deepEqual(loud, ['beep', 'shake', 'flash', 'beep']);
  assert.deepEqual(keyframes('flash').map((k) => k.decls), [{ '--face': 'var(--pink)' }]);
  const face = declared('.clock::before');
  assert.match(face.background, /^var\(--face,#[0-9A-F]{6}\)$/);
  assert.match(face.mask, /^url\(img\/clock-fill\.svg\)/, 'the colour stops at his wobbly box');
});

test('John 2026-12-27: privacy, terms and licences in the footer are his drawings and still work as links and a drawer', () => {
  const foot = html.match(/<footer class="foot"[\s\S]*?<\/footer>/)[0];
  for (const page of ['privacy', 'terms']) assert.match(foot, new RegExp(`<a class="drawn" href="${page}\\.html"><img src="img/${page}\\.svg" width="\\d+" height="\\d+" alt="${page}"></a>`));
  assert.match(foot, /<details class="licences">\s*<summary class="drawn"><img src="img\/licences\.svg" width="\d+" height="\d+" alt="licences"><\/summary>/);
  assert.doesNotMatch(foot, /bevel/);
  assert.equal(declared('.foot-links .drawn img').height, '2.75rem', 'tall enough to tap');
});
