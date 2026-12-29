import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css, blocks, outsideMedia } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
const page = html.slice(html.indexOf('<body'), html.indexOf('<dialog class="window photo'));
const footer = page.match(/<footer[\s\S]*?<\/footer>/)[0];
const sofar = page.match(/<article class="tile tile-sofar[\s\S]*?<\/article>/)[0];
const LINE = page.match(/<p class="lede">([\s\S]*?)<\/p>/)[1].replace(/<[^>]+>/g, '');

test('the line a friend sees when the link is shared is the welcome sentence on the page, and the title above it says robot seal', () => {
  assert.ok(html.includes(`<meta name="description" content="${LINE}">`), 'the Google line');
  assert.ok(html.includes(`<meta property="og:description" content="${LINE}">`), 'the share line');
  assert.match(html, /<meta property="og:title" content="[^"]*robot seal/);
  assert.doesNotMatch(html, /hums back/, 'she cannot hum yet');
});

test('so far comes right after the problem and the fix, before the rooms she cannot visit yet', () => {
  const names = [...page.matchAll(/window-name">([^<]+)</g)].map((m) => m[1]);
  const at = names.indexOf('the problem');
  assert.deepEqual(names.slice(at, at + 4), ['the problem', 'the fix', 'so far', 'mornings']);
  assert.equal(declared('.tile-sofar', desk)['grid-area'], '3/2/4/5', 'a whole laptop row');
});

test('no two laptop windows share a grid box and no box is left empty', () => {
  const seen = new Set();
  for (const sel of ['.tile-problem', '.tile-far', '.tile-sofar', '.tile-alarm', '.day', '.tile-who', '.tile-stickers', '.tile-why', '.tile-ask']) {
    const [r, c, r2 = r + 1, c2 = c + 1] = declared(sel, desk)['grid-area'].split('/').map(Number);
    for (let y = r; y < r2; y++) for (let x = c; x < c2; x++) if (x !== 3) {
      assert.ok(!seen.has(`${y}/${x}`), `${sel} sits on another window at ${y}/${x}`);
      seen.add(`${y}/${x}`);
    }
  }
  assert.equal(seen.size, 14, 'rows 2 to 8, two columns each');
});

test('John 2026-12-27: the so far picture is the photo of her real first parts, with the only drawn play on the page, and it opens the updates', () => {
  const link = sofar.match(/<a class="snap" href="#updates">([\s\S]*?)<\/a>/)?.[1] ?? '';
  assert.match(link, /<img src="img\/first-parts\.webp" width="1100" height="660" alt="" loading="lazy"/);
  assert.match(link, /<img class="play" src="img\/play\.svg" width="534" height="220" alt="play the video of Belfy&#39;s first parts">/);
  assert.equal(page.split('img/play.svg').length - 1, 1, 'one drawn play outside the pop-up');
  assert.match(html, /id="tab-robot"[^>]*aria-selected="true"/, 'the pop-up starts on the real robot');
  assert.equal(readFileSync(new URL('../updates/2026-12-26-tall.webp', import.meta.url)).toString('latin1', 8, 12), 'WEBP', 'the still of the video it opens');
  assert.doesNotMatch(page, /first-chip/);
});

test('the first parts photo is a real webp that carries no EXIF or other hidden notes about where or when it was taken', () => {
  const file = readFileSync(new URL('../img/first-parts.webp', import.meta.url));
  assert.equal(file.toString('latin1', 0, 4) + file.toString('latin1', 8, 12), 'RIFFWEBP');
  const chunks = [];
  for (let at = 12; at + 8 <= file.length;) {
    chunks.push(file.toString('latin1', at, at + 4));
    const size = file.readUInt32LE(at + 4);
    at += 8 + size + (size % 2);
  }
  assert.deepEqual(chunks, ['VP8 '], 'only the picture itself');
});

test('it says she beeps, not that she answers', () => {
  assert.match(sofar, /<h2 id="sofar-title">what she can do today<\/h2>/);
  assert.doesNotMatch(html, /answers back/);
});

test('who makes her is on the first screen, with faces big enough to see, and the whole line opens the notes', () => {
  assert.match(page, /<p class="made-by"><a href="#founder"><img class="founder-photo" src="img\/john-mirror\.jpg"[^>]*><img class="founder-photo" src="img\/mj\.jpg"[^>]*><img class="founder-photo" src="img\/ritojit\.jpg"[^>]*>made by john, mj &amp; ritojit, college students<\/a><\/p>/);
  const face = declared('.made-by .founder-photo', outsideMedia);
  assert.deepEqual([face.width, face.height], ['2.5rem', '2.5rem']);
  assert.equal(declared('.made-by a', outsideMedia)['min-height'], '2.75rem', 'a full size tap');
  assert.equal(declared('.made-by').top, '-2.75rem');
  assert.equal(declared('.welcome>.window-bar')['margin-bottom'], '2.75rem', 'the grey strip is as tall as the line');
});

test('John 2026-12-28, three founders on the strip: on a phone the faces overlap a little and two lines still fit the 44px strip, so no name runs off the window', () => {
  for (const rem of [20, 23.4, 24.4, 30]) {
    assert.equal(declaredAt('.made-by .founder-photo+.founder-photo', rem)['margin-left'], '-1rem', `${rem}rem`);
    assert.deepEqual([declaredAt('.made-by a', rem)['line-height'], declaredAt('.hero .made-by a', rem)['white-space']], ['1.25rem', undefined], `${rem}rem`);
  }
  assert.equal(declaredAt('.made-by .founder-photo+.founder-photo', 80)['margin-left'], undefined, 'side by side on a laptop');
});

test('the last lines match the rest of the page: a prototype that cannot float yet, and free', () => {
  assert.match(footer, /<p>Belfy is a prototype and can(&#39;|')t float yet\.<\/p>/);
  assert.match(page, /<p>joining is free\. no price yet\.<\/p>/);
  assert.doesNotMatch(html, /concept|exist yet/i);
  assert.equal(page.replace('54% of about 65,000 college students asked', '').match(/college students/g).length, 1, 'who we are is said once, at the top; the study counts other students');
});

test('the page has 688 words at most: the 634 rule, plus the comic, the rooms title and the reason at the top (John 2026-12-27, "the why is extremely important"), not counting the note Ritojit wrote (John 2026-12-28)', () => {
  const words = page.replace(/<button[^>]*id="tab-ritojit"[\s\S]*?<\/button>|<div class="window-body" id="letter-ritojit"[\s\S]*?(?=<\/dialog>)|<details class="licences">[\s\S]*?<\/details>|<noscript>[\s\S]*?<\/noscript>|<svg[\s\S]*?<\/svg>/g, '').replace(/<[^>]+>/g, ' ').replace(/&#39;/g, "'").split(/\s+/).filter((w) => /\w/.test(w));
  assert.ok(words.length <= 688, `${words.length} words`);
});

test('on a tablet the photo sits beside the words, so it is never stretched bigger than it is', () => {
  const body = declaredAt('.tile-sofar .tile-body', 48);
  assert.equal(body.display, 'grid');
  assert.equal(body['grid-template-columns'], 'minmax(0,1fr) min(52%,31rem)');
});

test('on a tablet the stickers stand beside the shelf and who it is for, not across the whole page', () => {
  const bento = page.slice(page.indexOf('<div class="bento">'), page.indexOf('<div class="day">'));
  const shelf = bento.match(/tile-wide|days-title/g).length + 2;
  assert.equal(declaredAt('.tile-stickers', 48)['grid-area'], `${shelf}/2/${shelf + 2}`, 'its top lines up with the shelf, so no hole is left');
});

test('the keyboard ring on the photo is drawn inside it, where the window cannot cut it off', () => {
  assert.equal(declared('.snap:focus-visible', outsideMedia)['outline-offset'], '-4px');
  assert.equal(declared('.snap', outsideMedia).isolation, 'isolate');
  assert.equal(declared('.snap>img:first-child', outsideMedia)['z-index'], '-1', 'the photo sits under the ring');
});
