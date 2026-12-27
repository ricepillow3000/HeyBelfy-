import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { html, css, js } from './source.mjs';

test('the round vector seal stamp is gone: no symbol, no copy of it, no blink rules for it', () => {
  assert.doesNotMatch(html, /<symbol id="belfy"|href="#belfy"/);
  assert.doesNotMatch(css, /\.desk-seal|\.band-seal|\.cta-seal|\.peek-b|\.scene\b/);
});

test('one Belfy only: the small face picture is deleted and nothing points at it', () => {
  assert.equal(existsSync(new URL('../img/belfy-face.png', import.meta.url)), false);
  for (const [name, text] of [['index.html', html], ['style.css', css], ['app.js', js]]) assert.doesNotMatch(text, /belfy-face|seal-art|snack-seal/, name);
});

test('the big seal in the bubble is the only big Belfy, so no photo, symbol or background shows her; John 2026-12-23: the big glass Belfy shows once, at the top, and the small pixel Belfy, the room photos, the time machine and her first board are allowed', () => {
  const peek = html.match(/<button class="win-logo"[\s\S]*?<\/button>/)[0];
  assert.match(peek, /<span class="logo-body">/, 'the bubble button holds her');
  const rest = html.replace(peek, '');
  const pictures = [...rest.matchAll(/<img\b[^>]*>/g)].map((m) => m[0]);
  assert.ok(pictures.length >= 1, 'the page still has its other pictures to check');
  const allowed = ['john.jpg', 'mj.jpg', 'mj-mirror.webp', 'belfy-pixel.svg', 'google-g.png', 'place-good.webp', 'place-bad.webp', 'place-bed.webp', 'place-desk.webp', 'place-door.webp', 'place-shelf.webp', 'seal-harp-pup.png', 'seal-rock.png', 'seal-swim.png', 'sandworm.webp', 'nap-time.webp', 'mirror-check.webp', 'time-machine.svg', 'first-chip.webp'];
  for (const img of pictures) {
    assert.ok((allowed.some((f) => img.includes(`src="img/${f}"`)) || /src="gif\/(babyseal|harbor|sandseal|furpup|ribbonpup|spottedpup|hoodedpup|alarm)\.webp"/.test(img)), `${img} is one of John's photos or drawings`);
    assert.doesNotMatch(img.replace('belfy-pixel.svg', ''), /belfy|seal-art|pat\b/, 'no picture file is a Belfy except the pixel sprite John asked for');
  }
  assert.doesNotMatch(rest, /<use\b[^>]*href="#(?!peak"|letters")[^"]*"/, 'no symbol but the small pixel decor and the wordmark letters is reused');
  assert.doesNotMatch(rest, /<img[^>]*class="[^"]*\bbelfy\b/);
  for (const url of css.replace(/url\("data:image\/svg\+xml,[^"]*"\)/g, 'url("data:image/svg")').matchAll(/url\(([^)]+)\)/g)) assert.match(url[1], /^["']?(img\/(room|place-ask)\.webp|fonts\/|data:image\/svg)/, `${url[1]} is not a seal picture`);
  assert.equal((html.match(/viewBox="0 0 200 200"/g) || []).length, 1, 'only the bubble draws her');
});
