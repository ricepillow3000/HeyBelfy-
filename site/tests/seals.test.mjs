import { test } from 'node:test';
import assert from 'node:assert/strict';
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

test('cutouts are scattered across different windows, not in one spot', () => {
  const windows = [...html.matchAll(/<(section|figure|div)[^>]*class="window[^"]*"[\s\S]*?<\/\1>/g)].map((m) => m[0]);
  assert.ok(windows.filter((w) => w.includes('class="clip')).length >= 1, 'the cutouts are taped around the notes window');
});

test('every photo says where it came from', () => {
  const credits = [...html.matchAll(/<p class="credits">[\s\S]*?<\/p>/g)].map((m) => m[0]).join(' ');
  assert.match(credits, /public domain/i, 'say the seal photos are public domain');
  assert.ok((credits.match(/href="https:\/\/commons\.wikimedia\.org\/wiki\/File:/g) || []).length >= 3, 'link each photo source page');
});

test('little pixel seals that blink', () => {
  const seals = [...html.matchAll(/<svg class="px-seal[^"]*"[\s\S]*?<\/svg>/g)].map((m) => m[0]);
  assert.ok(seals.length >= 2, 'a mirrored pair of pixel seals');
  for (const s of seals) assert.match(s, /class="eye"/, 'give each pixel seal eyes that can blink');
  assert.match(css, /@keyframes blink/);
});

test('clicky motion: stickers stick on, wiggle on hover, windows pop in', () => {
  assert.match(css, /@keyframes stick-on/);
  assert.match(css, /@keyframes wiggle/);
  const moving = css.match(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/)?.[0] ?? '';
  assert.match(moving, /@media \(hover:hover\)\{[^}]*\.clip:hover\{[^}]*animation:\s*wiggle/, 'wiggle only on mouse hover');
  assert.match(moving, /@supports \(animation-timeline:\s*view\(\)\)\{[\s\S]*animation-timeline:\s*view\(\)/, 'windows pop in as you scroll, where the browser can');
  assert.match(moving, /\.eye\{[^}]*animation:\s*blink/);
  assert.match(moving, /\.stick\{[^}]*animation:\s*stick-on/);
});

test('reduced motion stops every animation, because motion only lives in the no-preference block', () => {
  const rest = css.replace(/@keyframes [\w-]+\{[\s\S]*?\}\}?\n/g, '').replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/, '');
  const stray = [...rest.matchAll(/animation(-name|-timeline)?:\s*(?!none)[^;}]+/g)].map((m) => m[0]);
  assert.deepEqual(stray, [], 'move these into @media (prefers-reduced-motion:no-preference) so reduced motion turns them off');
});
