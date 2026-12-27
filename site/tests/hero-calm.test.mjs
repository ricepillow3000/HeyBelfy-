import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css, sections } from './source.mjs';
import { declaredAt, rulesIn } from './css.mjs';

const hero = sections().find((s) => s.cls === 'hero').html;

test('the hero shows no progress bar and no download line', () => {
  assert.doesNotMatch(html, /class="dl"|\.dl\b/);
  assert.doesNotMatch(hero, /pixel-note/);
});

test('John 2026-12-27: the four Windows 98 toys are small sprites drawn on whole pixel steps, so their pixels are all the same size', () => {
  for (const name of ['pc', 'mine', 'floppy', 'bin']) {
    const [, wide, tall] = html.match(new RegExp(`<img src="img/toy-${name}\\.svg" width="(\\d+)" height="(\\d+)"`)).map(Number);
    assert.deepEqual([wide, tall], [32, 32], name);
    const art = readFileSync(new URL(`../img/toy-${name}.svg`, import.meta.url), 'utf8');
    const [, w, h] = art.match(/viewBox="0 0 (\d+) (\d+)"/).map(Number);
    assert.deepEqual([wide % w, tall % h], [0, 0], `${name}: ${w} art pixels in ${wide}px`);
    assert.match(art, /shape-rendering="crispEdges"/, name);
  }
  const sized = rulesIn(css).filter((r) => r.decls.width || r.decls.height).flatMap((r) => r.sels).filter((sel) => /\.toys?\b.*\bimg$/.test(sel) && !sel.startsWith('.desk-icons '));
  assert.deepEqual(sized, [], 'no rule stretches a toy off its pixels');
});

test('Belfy is the star but not a hog: up to 23.5rem on a laptop, shrinking with the height so the fine print stays above the taskbar and with the width so both tiles stay on the screen, and 16rem on a tablet', () => {
  const hero = declaredAt('.hero', 90);
  assert.equal(hero['--belfy'], 'clamp(9rem,calc((100svh - 26.875rem - 2.04 * var(--f)) / 1.23),min(23.5rem,calc((100vw - 4rem) / 3.14)))');
  assert.equal(hero['--f'], 'clamp(3rem,min(6.667vw,calc(20svh - 6.5rem)),7rem)');
  assert.equal(declaredAt('.stage', 90).width, 'var(--belfy)');
  assert.equal(declaredAt('.win-logo', 90).width, '100%');
  const belfy = (w, h) => { const f = Math.min(Math.max(48, Math.min(w * 0.06667, h * 0.2 - 104)), 112); return Math.min(376, Math.max(144, (h - 430 - 2.04 * f) / 1.23)); };
  assert.ok(belfy(1440, 900) >= 254 && belfy(1280, 800) >= 205 && belfy(1920, 1080) >= 340 && belfy(1280, 720) >= 155 && belfy(1366, 768) >= 190, 'about 256 at 1440, 208 at 1280x800, 156 on a 720 tall screen and 192 on 768');
  assert.equal(declaredAt('.win-logo', 60).width, '16rem');
});

test('the hero order is one clean line: headline, line, Belfy, then the form, each one step after the other', () => {
  const order = (sel) => Number(declaredAt(sel, 23.4).order);
  const seq = ['.hero-copy h1', '.hero-copy .lede', '.stage', '.hero-copy .waitlist'].map(order);
  assert.deepEqual(seq, [2, 3, 4, 5]);
  assert.equal(declaredAt('.hero', 90).display, 'grid');
});
