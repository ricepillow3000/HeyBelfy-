import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css, sections } from './source.mjs';
import { rulesIn } from './css.mjs';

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

