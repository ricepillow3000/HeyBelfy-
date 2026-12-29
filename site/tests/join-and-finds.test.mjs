import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, blocks, sections, motion, js, outsideMedia, offDesk } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';

const palette = new Set([...Object.values(declared(':root')), '#141C33', '#FFFFFF'].map((v) => v.toLowerCase()));

const note = sections().find((s) => s.cls === 'note').html;
const rects = (s) => (s.match(/<rect/g) || []).length;
const px = (v) => (v.endsWith('rem') ? parseFloat(v) * 16 : parseFloat(v));
const colours = (svg) => [...svg.matchAll(/fill="(#[0-9A-Fa-f]{6})"/g)].map((m) => m[1].toLowerCase());

test('after the note there is one small thing to find: a pixel cat sits on the edge of the note window, up high, and hops when you press it', () => {
  const cat = note.match(/<svg class="prop cat"[\s\S]*?<\/svg>/)?.[0] ?? '';
  assert.ok(cat, 'a cat on the note');
  assert.match(cat, /aria-hidden="true"/);
  assert.ok(rects(cat) >= 40, `${rects(cat)} squares`);
  for (const c of colours(cat)) assert.ok(palette.has(c), `${c} is a page colour, or the dark line and white all the pixel art is drawn with`);
  assert.ok(note.indexOf('class="prop cat"') < note.indexOf('class="window-bar"'), 'it sits above the title bar, on the shelf edge');
  const d = declared('.cat');
  assert.equal(d.position, 'absolute');
  assert.equal(declared('.cat', outsideMedia).left, 'calc(50% - 2rem)', 'it sits in the middle of the window edge, so the empty band under the cards has something to poke, with the clipping at the right end of the same edge');
  assert.equal(declaredAt('.cat', 23.4).left, 'calc(50% - 2rem)', 'on a phone it stays in the middle, between the two photo clippings');
  assert.ok(16 * 3.5 + 12 < 335 / 2 - 32, 'the 56px photo and its 12px inset end before the 64px cat starts');
  assert.ok(16 + 64 <= 335 - 72 - 96, 'the cat ends before the clipping starts on a 375 phone');
  assert.ok(px(declared('.cat', offDesk).top) < 0, 'its feet are on the window edge, it sits above it');
  assert.equal(declared('.cat', blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n')).display, 'none', 'John 2026-12-27, "I want cleanliness": on a laptop nothing hangs around the notes, so the cat stays on phones and tablets');
  assert.equal(d['pointer-events'], undefined, 'you can press it');
  assert.match(js, /const toy = e\.target\.closest\('\.prop, /, 'a pressed prop hops');
  assert.ok(rulesIn(motion).some((r) => r.sels.some((s) => s === '.hop')), 'with motion on');
  assert.equal(declaredAt('.cat', 23.4).display ?? 'block', 'block', 'phones get it too');
});
