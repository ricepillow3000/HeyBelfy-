import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { blocks, css, html, js, sections } from './source.mjs';
import { declared, declaredAt, keyframes, rulesIn } from './css.mjs';
import { ratio, resolve } from './colour.mjs';

const at = (f) => new URL(`../${f}`, import.meta.url);
const read = (f) => readFileSync(at(f), 'utf8');
const hero = sections().find((s) => s.cls === 'hero').html;
const pals = Object.fromEntries([...hero.matchAll(/<div class="pals (\w)">([\s\S]*?)<\/div>/g)].map((m) => [m[1], m[2]]));
const OLD = ['5F6DAE', '8C97C9', '4A5594', '2D3160', 'ECE6E6', '3F4B8C', 'DE98A4', 'C3C6DE', 'FFFAF1', '3D4677', 'C5CCE8'];

test('John 2026-12-25: the soft lavender colors are everywhere, and none of the dusky ones is left in the page, the styles or the small print pages', () => {
  const root = declared(':root');
  assert.deepEqual(Object.fromEntries(['sea', 'peri', 'deep', 'icy', 'link', 'ink', 'pink', 'idle', 'white', 'desk'].map((n) => [n, root[`--${n}`]])), { sea: '#7F8FE0', peri: '#A9B4EE', deep: '#34387F', icy: '#F3E9F1', link: '#414CA0', ink: '#1F2347', pink: '#FFA9BF', idle: '#D3D8F8', white: '#FFFBF5', desk: '#B4BFF5' });
  for (const f of ['index.html', 'style.css', 'privacy.html', 'terms.html']) assert.deepEqual(OLD.filter((hex) => new RegExp(hex, 'i').test(read(f))), [], f);
  for (const f of ['index.html', 'privacy.html', 'terms.html']) assert.match(read(f), /<meta name="theme-color" content="#B4BFF5">/, f);
});

test('John 2026-12-25: words straight on the desk are ink and hold 4.5 to 1, and every focus ring on it holds 3 to 1', () => {
  const desk = resolve('var(--desk)');
  for (const sel of ['.hero', '.nav-links a', '.desk-icon', '.desk-icon span', '.desk-icons .toy span']) assert.ok(ratio(resolve(declared(sel).color), desk) >= 4.5, sel);
  for (const r of rulesIn(css).filter((x) => x.sels.some((s) => /:focus-visible/.test(s)) && !x.sels.every((s) => /^\.foot /.test(s)))) {
    const color = r.decls['outline-color'] ?? r.decls.outline?.match(/var\(--\w+\)/)?.[0];
    if (color) assert.ok(ratio(resolve(color), desk) >= 3, r.sels.join());
  }
});

test('John 2026-12-25: the top is an open desk with no welcome window: headline, line, email form, Belfy, then her pals', () => {
  assert.doesNotMatch(html, /class="welcome|class="capsule"|>welcome</);
  assert.doesNotMatch(css, /\.welcome|\.capsule[^-]/);
  assert.doesNotMatch(js, /\.welcome/);
  assert.doesNotMatch(hero, /class="window/);
  const order = ['<h1', 'class="lede"', 'id="email"', 'class="made-by"', 'class="privacy"', 'class="stage"', 'class="pals l"', 'class="pals r"', 'class="desk-icons"'].map((s) => hero.indexOf(s));
  assert.ok(order.every((n, i) => n > (order[i - 1] ?? 0)), order.join());
});

test('John 2026-12-25: two seal photos and one toy keep her company on each side, and the other photos and toys stay in the stickers window', () => {
  const photos = (part) => [...part.matchAll(/data-video="gif\/(\w+)"/g)].map((m) => m[1]);
  assert.deepEqual(photos(pals.l), ['babyseal', 'spottedpup']);
  assert.deepEqual(photos(pals.r), ['hoodedpup', 'furpup']);
  assert.match(pals.l, /class="mountain"/);
  assert.match(pals.r, /class="time-machine"/);
  const sheet = html.match(/<div class="sheet">([\s\S]*?)<\/div>/)[1];
  assert.deepEqual(photos(sheet), ['harbor', 'ribbonpup', 'sandseal', 'alarm']);
  assert.doesNotMatch(sheet, /mountain/);
  for (const toy of ['toy-pc', 'toy-ball', 'toy-floppy', 'toy-bin']) assert.ok(!hero.includes(toy), toy);
});

test('John 2026-12-25: phones keep one photo and one toy on each side, short phones drop them before any word shrinks', () => {
  assert.equal(declaredAt('.pals .gif+.gif', 24).display, 'none');
  assert.notEqual(declaredAt('.pals .gif+.gif', 60).display, 'none');
  assert.match(css, /@container \(max-height:8rem\)\{\.pals \.gif\{display:none\}\}/);
});

test('John 2026-12-25: Belfy is big: 10rem on a normal phone and never under 12rem on a normal laptop', () => {
  const size = () => [...css.matchAll(/--belfy:clamp\(([\d.]+)rem,calc\((?:100svh|var\(--vh,100svh\)) - ([\d.]+)rem\),([\d.]+)rem\)/g)].map((m) => m.slice(1).map(Number));
  const at = ([low, off, high], px) => Math.min(high, Math.max(low, px / 16 - off));
  const all = size();
  assert.ok(all.length >= 2, 'one size rule for phones and one for wide screens');
  assert.ok(all.some((r) => at(r, 844) >= 10), 'a phone');
  const laptop = declared('.hero', blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n'))['--belfy'].match(/^clamp\(([\d.]+)rem,calc\(100svh - ([\d.]+)rem\),([\d.]+)rem\)$/).slice(1).map(Number);
  for (const px of [720, 768, 900]) assert.ok(at(laptop, px) >= 12, `${px}`);
});

test('John 2026-12-25: every room is the new pixel art at its own size, the photos are deleted and so are their licence lines', () => {
  const rooms = [...html.matchAll(/<img class="room" src="img\/room-(\w+)\.svg" width="(\d+)" height="(\d+)"/g)].map((m) => m.slice(1).join());
  assert.deepEqual(rooms, ['good,80,96', 'bad,80,96', 'bed,160,96', 'desk,160,96', 'door,160,96', 'shelf,160,96']);
  assert.equal(declared('.room')['image-rendering'], 'pixelated');
  assert.equal(declared('.room')['object-fit'], undefined);
  for (const n of ['good', 'bad', 'bed', 'desk', 'door', 'shelf', 'ask']) assert.ok(!existsSync(at(`img/place-${n}.webp`)), n);
  assert.ok(!existsSync(at('img/room.webp')));
  assert.doesNotMatch(html + css, /place-\w+\.webp|room\.webp/);
  assert.doesNotMatch(html, /365 Bloor|photo-credits|data-photo/);
  assert.match(html, /The animated stickers are from Wikimedia Commons/);
});

test('John 2026-12-25: in the bedroom she peeks over the nightstand, and the move out and back keeps her cut on its top edge', () => {
  const hiding = declared('.tile-alarm .belfy-px:not(:focus-visible)')['clip-path'];
  assert.equal(hiding, 'inset(-20% -20% 37.5% -20%)');
  assert.match(html, /aria-label="Belfy hiding behind the nightstand: tap to give her a squish"/);
  const vars = Object.fromEntries([...html.match(/style="([^"]*)"><img class="room" src="img\/room-bed\.svg"/)[1].matchAll(/--(\w+):(\d+)/g)].map((m) => [m[1], +m[2]]));
  const up = keyframes('wake').find((k) => k.at.includes(15) && k.at.includes(94)).decls;
  const rise = vars.by - vars.py + 12;
  const cut = +up['clip-path'].match(/^inset\(\S+ \S+ (-?[\d.]+)% /)[1];
  assert.ok(Math.abs(37.5 - cut - (rise / 32) * 100) < 0.01, 'the cut line stands still while she rises');
});

test('John 2026-12-25: the ask is a plain light page with ink words', () => {
  const ask = declared('.tile-ask .tile-body');
  assert.equal(ask.background, undefined);
  assert.equal(ask.color, undefined);
  assert.ok(ratio(resolve('var(--ink)'), resolve(declared('.tile-body').background)) >= 4.5);
});

test('John 2026-12-25: no dark shadow falls from her bubble onto the email box', () => {
  assert.equal(rulesIn(css).some((r) => r.sels.includes('.stage::before')), false);
  assert.doesNotMatch(css, /--fall/);
});

test('John 2026-12-25: the photos at the top never slow the first look: their films wait until the page has loaded, and each group loads its own', () => {
  assert.match(js, /addEventListener\('load', /);
  assert.doesNotMatch(js, /gifsSeen/);
});

test('John 2026-12-25: on a short phone Belfy is still the star, at least one and a half times as wide as the toys beside her', () => {
  const small = declared('.hero', blocks(css, '@media (min-width:22rem) and (max-width:47.99rem)').join('\n').replaceAll(':where([data-phone=short]) ', ''));
  const [low, off, high] = small['--belfy'].match(/^clamp\(([\d.]+)rem,calc\(var\(--vh,100svh\) - ([\d.]+)rem\),([\d.]+)rem\)$/).slice(1).map(Number);
  for (const px of [640, 667, 700]) assert.ok(Math.min(high, Math.max(low, px / 16 - off)) >= 1.5 * parseFloat(small['--toy']), `${px}`);
});
