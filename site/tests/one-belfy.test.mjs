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

test('the big seal in the bubble is the only big Belfy, so no photo, symbol or background shows her; John 2026-12-27: his big drawing shows once, at the top, and his small Belfy, his drawn words and buttons, the room photos, the time machine, the Win98 icons on the desk, in the start menu and under the stickers, and the photo of the first parts are allowed', () => {
  const peek = html.match(/<button class="win-logo"[\s\S]*?<\/button>/)[0];
  assert.match(peek, /<span class="logo-body">/, 'the bubble button holds her');
  const rest = html.replace(peek, '');
  const pictures = [...rest.matchAll(/<img\b[^>]*>/g)].map((m) => m[0]);
  assert.ok(pictures.length >= 1, 'the page still has its other pictures to check');
  const drawn = ['wordmark', 'belfy-small', 'join-round', 'join-square', 'read-notes', 'nav-does', 'nav-notes', 'ring-alarm', 'bad-day', 'wave-left', 'clock', 'wave-right', 'song', 'play', 'privacy', 'terms', 'licences', 'bar-start', 'bar-globe', 'bar-mail', 'bar-notes', 'bar-dish', 'bar-calendar', 'desk-room', 'desk-note', 'desk-updates', 'desk-picture', 'menu-updates', 'menu-alarm', 'menu-so-far', 'menu-who', 'menu-problem', 'menu-fix', 'menu-ask', 'menu-notes', 'toy-pc', 'toy-mine', 'toy-floppy', 'toy-bin'];
  const allowed = [...drawn.map((name) => `${name}.svg`), 'belfy-crayon.webp', 'penelope.webp', 'penelope-face.webp', 'nikolai-face.webp', 'at-laptop.webp', 'at-drums.webp', 'moon-window.webp', 'string.webp', 'fish.webp', 'phone.webp', 'phone-blank.webp', 'note.webp', 'switch-sun.webp', 'switch-dark.webp', 'switch-light.webp', 'switch-moon.webp', 'john-mirror.jpg', 'mj.jpg', 'ritojit.jpg', 'mj-mirror.webp', 'where-we-build.webp', 'google-g.png', 'place-good.webp', 'place-bad.webp', 'place-bed.webp', 'place-desk.webp', 'place-door.webp', 'place-shelf.webp', 'seal-harp-pup.png', 'seal-rock.png', 'seal-swim.png', 'sandworm.webp', 'nap-time.webp', 'mirror-check.webp', 'time-machine.svg', 'first-parts.webp'];
  for (const img of pictures) {
    assert.ok((allowed.some((f) => img.includes(`src="img/${f}"`)) || /src="gif\/(babyseal|harbor|sandseal|furpup|ribbonpup|spottedpup|hoodedpup|alarm|swimseal)\.webp"/.test(img)), `${img} is one of John's photos or drawings`);
    assert.doesNotMatch(img.replace(/belfy-(?:small\.svg|crayon\.webp)/, ''), /belfy|seal-art|pat\b/, 'no picture file is a Belfy except the small one John drew');
  }
  assert.doesNotMatch(rest, /<use\b/, 'no symbol is reused, now that the pixel mountain is gone');
  assert.doesNotMatch(rest, /<img[^>]*class="[^"]*\bbelfy\b/);
  for (const url of css.replace(/url\("data:image\/svg\+xml,[^"]*"\)/g, 'url("data:image/svg")').matchAll(/url\(([^)]+)\)/g)) assert.match(url[1], /^["']?(img\/(room|place-ask|switch-box|switch-knob)\.webp$|img\/(google-box|clock-fill|menu-strip)\.svg$|fonts\/w95fa\.woff$|data:image\/svg)/, `${url[1]} is not a seal picture`);
  assert.match(peek, /<g class="seal-body"/);
  assert.doesNotMatch(rest, /class="(seal-body|gaze|cheek)"/, 'only the bubble draws her');
});
