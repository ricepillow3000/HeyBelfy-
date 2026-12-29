import { test } from 'node:test';
import assert from 'node:assert/strict';
import { still } from './source.mjs';
import { readFileSync, statSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const clips = [...html.matchAll(/<img class="clip[^"]*"[^>]*>/g)].map((m) => m[0]);

test('real seal photos are stuck around like newspaper cutouts', () => {
  assert.ok(clips.length >= 3, 'stick at least 3 seal cutouts on the page as <img class="clip">');
  for (const c of clips) {
    const src = c.match(/src="(img\/seal-[a-z-]+\.png)"/)?.[1];
    assert.ok(src, `${c}: use a cutout from site/img/seal-*.png`);
    assert.ok(statSync(new URL(`../${src}`, import.meta.url)).size < 40_000, `${src}: keep each cutout under 40 KB`);
    assert.match(c, /alt=""/, 'cutouts are decoration, so alt=""');
    assert.ok(Number(c.match(/width="(\d+)"/)?.[1]) <= 160, 'keep the cutouts small, like stickers (width 160 or less)');
  }
});

test('the cutouts are taped around the notes window and no other', () => {
  const windows = [...html.matchAll(/<(section|figure|div|dialog)[^>]*class="window[^"]*"[\s\S]*?<\/\1>/g)].map((m) => m[0]);
  assert.deepEqual(windows.filter((w) => w.includes('class="clip')).map((w) => w.match(/class="([^"]*)"/)[1]), ['window win-founder reveal']);
});

test('every photo says where it came from', () => {
  const credits = [...html.matchAll(/<p class="credits">[\s\S]*?<\/p>/g)].map((m) => m[0]).join(' ');
  assert.match(credits, /public domain/i, 'say the seal photos are public domain');
  assert.ok((credits.match(/href="https:\/\/commons\.wikimedia\.org\/wiki\/File:/g) || []).length >= 3, 'link each photo source page');
});

test('John 2026-12-27: his big seal blinks with both eyes, and one small seal he drew sits with the toys', () => {
  const big = html.match(/<span class="logo-body">([\s\S]*?)<\/svg>/)[1];
  assert.equal([...big.matchAll(/<path [^>]*class="eye"/g)].length, 2, 'two eyes that can blink');
  assert.match(css, /@keyframes blink/);
  const small = [...html.matchAll(/<[^>]*class="px-seal[^"]*"[^>]*>/g)].map((m) => m[0]);
  assert.equal(small.length, 1, 'HB-337: one small seal, not a pair');
  assert.match(small[0], /^<img [^>]*src="img\/belfy-small\.svg"[^>]*alt=""/, 'his drawing, and decoration for a screen reader');
});

test('clicky motion: stickers stick on, wiggle on hover, windows wipe in', () => {
  assert.match(css, /@keyframes stick-on/);
  assert.match(css, /@keyframes wiggle/);
  const moving = css.match(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/)?.[0] ?? '';
  assert.match(moving, /@media \(hover:hover\)\{[^}]*\.clip:hover\{[^}]*animation:\s*wiggle/, 'wiggle only on mouse hover');
  assert.match(moving, /\.js-reveal \.reveal\.in::after\{[^}]*animation:wipe/, 'windows wipe in once as they show');
  assert.match(moving, /\.eye\{[^}]*animation:\s*blink/);
  assert.match(moving, /\.stick\{[^}]*animation:\s*stick-on/);
});

test('reduced motion stops every animation, because motion only lives in the no-preference block', () => {
  const rest = still.replace(/@keyframes [\w-]+\{[\s\S]*?\}\}?\n/g, '').replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/, '');
  const stray = [...rest.matchAll(/animation(-name|-timeline)?:\s*(?!none)[^;}]+/g)].map((m) => m[0]);
  assert.deepEqual(stray, [], 'move these into @media (prefers-reduced-motion:no-preference) so reduced motion turns them off');
});
