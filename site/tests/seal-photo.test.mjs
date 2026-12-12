import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const clips = [...html.matchAll(/<img class="clip[^"]*"[^>]*>/g)].map((m) => m[0]);

test('reduced motion stops every animation, because motion only lives in the no-preference block', () => {
  const rest = css.replace(/@keyframes [\w-]+\{[\s\S]*?\}\}?\n/g, '').replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/, '');
  const stray = [...rest.matchAll(/animation(-name|-timeline)?:\s*(?!none)[^;}]+/g)].map((m) => m[0]);
  assert.deepEqual(stray, [], 'move these into @media (prefers-reduced-motion:no-preference) so reduced motion turns them off');
});

test('John wants the seal newspaper photos back, taped on the notes window with their credits, and nowhere else', () => {
  const note = html.match(/<section class="note"[\s\S]*?<\/section>/)[0];
  assert.equal((note.match(/<button class="stick tape stick-/g) || []).length, 3, 'three different taped photos on the notes window: a mirrored pair on top and one below');
  assert.equal((html.match(/class="stick/g) || []).length, 3, 'and none anywhere else');
  assert.equal(new Set([...html.matchAll(/<img class="clip"[^>]*src="([^"]+)"/g)].map((m) => m[1])).size, 3, 'no photo is shown twice');
  assert.match(html, /Seal photos are public domain, via Wikimedia Commons/, 'the credit is back with them');
  assert.match(css, /\.stick\.tape::before/, 'tape is drawn in css');
});

test('the photos are a mirrored pair hanging flush above the notes window on a phone and a tablet, the bottom pair joins on a laptop, and all four sit outside the window edge there', async () => {
  const { declaredAt } = await import('./css.mjs');
  for (const rem of [23.4, 60]) {
    assert.equal(declaredAt('.stick-bl', rem).display, 'none', `bl is hidden at ${rem}rem`);
    assert.equal(declaredAt('.win-founder .stick-tl', rem).bottom, '100%', 'the left photo sits on top of the window edge, clear of the title bar');
    assert.equal(declaredAt('.win-founder .stick-tr', rem).bottom, '100%', 'the right photo too');
    assert.equal(declaredAt('.win-founder .stick-tl', rem).left, '.25rem');
    assert.equal(declaredAt('.win-founder .stick-tr', rem).right, '.25rem');
  }
  assert.equal(declaredAt('.stick', 23.4).width, '7.5rem', 'a phone photo is 120px wide so its headline reads at 7px or more');
  assert.equal(declaredAt('.stick', 60).width, '7.5rem');
  assert.equal(declaredAt('.stick', 23.4)['min-height'], '5.5rem', '88px tall, well over the 44px tap size');
  assert.deepEqual([declaredAt('.win-founder .stick-tl', 90).left, declaredAt('.win-founder .stick-tr', 90).right], ['calc(-1 * var(--w) - 1.5rem)', 'calc(-1 * var(--w) - 1.5rem)'], 'the top pair hangs a full width plus 24px off the window edges by the same amount');
  assert.equal(declaredAt('.win-founder .stick-bl', 90).left, 'calc(-1 * var(--w) - 1.5rem)', 'and so does the bottom one');
  assert.equal(declaredAt('.win-founder .stick-bl', 90).display, 'block');
  assert.equal(declaredAt('.stick', 90).width, 'var(--w)');
  assert.equal(declaredAt('.win-founder', 90)['--w'], 'min(10rem,calc((100vw - 45rem) / 2 - 3.5rem))', 'a full 10rem where there is room, and narrower where the art would be cut at the screen edge');
});

test('a finger can pull a clipping sideways while up and down still scrolls, and a toy takes every move', async () => {
  const { declared } = await import('./css.mjs');
  assert.equal(declared('.stick')['touch-action'], 'pan-y');
  assert.match(css.match(/canvas\.toy\{([^}]*)\}/)[1], /touch-action:pan-y/, 'a toy canvas lets a swipe up or down scroll');
  assert.equal(declared('.stick')['user-select'], 'none', 'a drag never selects the picture');
});
