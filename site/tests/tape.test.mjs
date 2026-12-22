import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { html, css, js } from './source.mjs';
import { declared, rulesIn } from './css.mjs';
import { ratio, resolve } from './colour.mjs';

const picture = (name) => readFileSync(new URL(`../img/${name}.svg`, import.meta.url), 'utf8');
const hero = html.slice(html.indexOf('<section class="hero"'), html.indexOf('</section>'));
const hex = (h) => [0, 2, 4].map((i) => parseInt(h.slice(i + 1, i + 3), 16));

test('John 2026-12-22: the old CRT pillow is gone, a camcorder tape layer takes its place at the very end of the page', () => {
  assert.doesNotMatch(html, /class="crt"/);
  assert.doesNotMatch(css, /\.crt\b|pillow-(wide|tall)/);
  for (const f of ['pillow-wide', 'pillow-tall']) assert.equal(existsSync(new URL(`../img/${f}.svg`, import.meta.url)), false, `${f} is deleted`);
  const tail = html.slice(html.lastIndexOf('</nav>'));
  assert.match(tail, /<\/nav>\n<div class="tape" aria-hidden="true"><\/div>\n<\/body>/);
  const tape = declared('.tape');
  assert.equal(tape.position, 'fixed');
  assert.equal(tape.inset, '0');
  assert.equal(tape['pointer-events'], 'none', 'never takes a tap');
  assert.ok(parseInt(tape['z-index']) > parseInt(declared('.start-menu')['z-index']), 'over the taskbar and the menu');
});

test('the tape is fine grain and a soft vignette, both pictures, faint enough that every word keeps 4.5 to 1', () => {
  assert.match(declared('.tape').background, /url\(img\/grain\.svg\)/);
  const grain = picture('grain');
  assert.match(grain, /<feTurbulence /, 'real film grain, not a pattern');
  assert.doesNotMatch(grain, /<(script|animate|set)|feDisplacementMap/);
  const strength = Number(grain.match(/<rect [^>]*opacity="([\d.]+)"/)[1]);
  assert.ok(strength > 0 && strength <= 0.12, `grain stays a whisper, ${strength}`);
  const mix = (c, a) => c.map((v) => v * (1 - a));
  for (const [ink, page] of [['--ink', '--white'], ['--ink', '--wall'], ['--ink', '--icy'], ['--white', '--indigo']]) {
    const [f, b] = [resolve(`var(${ink})`), resolve(`var(${page})`)];
    assert.ok(ratio(mix(f, strength * 0.5), mix(b, strength * 0.5)) >= 4.5, `${ink} on ${page} under the grain`);
  }
});

test('one tracking band rolls down the screen once when the page opens, only for people who are fine with motion, and nothing loops', () => {
  const band = rulesIn(css).filter((r) => r.sels.includes('.tape::after'));
  assert.ok(band.length, 'the band is the after layer of the tape');
  const motion = css.slice(css.indexOf('@media (prefers-reduced-motion:no-preference){'));
  assert.match(motion, /\.tape::after\{animation:track [\d.]+s [\w-]+ [\d.]+s (both|backwards|forwards)\}/, 'rolls once, after a short wait');
  assert.doesNotMatch(css, /\.tape[^{]*\{[^}]*infinite/, 'the tape never loops');
});

test('the hero is a camcorder viewfinder: a still REC, corner marks and a date stamp, hidden from screen readers and from taps', () => {
  const osd = hero.match(/<div class="osd" aria-hidden="true">([\s\S]*?)<\/div>/);
  assert.ok(osd, 'the overlay sits in the hero');
  assert.match(osd[1], /<p class="rec"><b><\/b>REC<\/p>/);
  assert.match(osd[1], /<time class="stamp"><\/time>/);
  assert.equal((osd[1].match(/<i class="mark"><\/i>/g) || []).length, 4, 'four corner marks');
  assert.equal(declared('.osd')['pointer-events'], 'none');
  assert.equal(declared('.osd')['font-family'], 'var(--mono)');
  assert.doesNotMatch(css, /\.rec[^{]*\{[^}]*animation/, 'the REC dot holds still, so the page keeps its loop budget and nothing flashes');
  assert.match(js, /stamp\.textContent = /, 'the stamp shows your own date and time');
});

test('the hero is a bright empty hallway, drawn in warm fluorescent yellows, and the words on it keep 4.5 to 1', () => {
  assert.match(declared('.hero').background, /^var\(--wall\) url\(img\/hall\.svg\) 50% 100%\/cover no-repeat$/);
  const hall = picture('hall');
  assert.doesNotMatch(hall, /<(script|animate|set)/);
  const colours = [...new Set(hall.match(/#[0-9A-Fa-f]{6}/g))];
  assert.ok(colours.length >= 4 && colours.length <= 9, `a small palette, ${colours.length}`);
  for (const c of colours) assert.ok(ratio(resolve('var(--ink)'), hex(c)) >= 4.5, `ink text over ${c}`);
});

test('the hero stops asking you to play: no psst note, and on a phone no stickers crowd the join button', () => {
  assert.doesNotMatch(html, /class="psst"/);
  assert.doesNotMatch(css, /\.psst/);
  assert.match(css, /\n\.gifs\{display:none\}\n/, 'hidden unless a wide screen asks for them');
  const shown = [...css.matchAll(/(@media [^{]*)\{(?:[^{}]*\{[^}]*\})*?[^{}]*\.gifs\{[^}]*display:block/g)].map((m) => m[1]);
  assert.deepEqual(shown, ['@media (min-width:80rem) and (min-height:35rem)'], 'only a wide desktop shows the stickers');
});
