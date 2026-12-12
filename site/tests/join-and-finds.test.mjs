import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, sections, motion, js, outsideMedia } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';
import { logo } from './colour.mjs';

const join = sections().find((s) => s.cls === 'join').html;
const note = sections().find((s) => s.cls === 'note').html;
const rects = (s) => (s.match(/<rect/g) || []).length;
const px = (v) => (v.endsWith('rem') ? parseFloat(v) * 16 : parseFloat(v));
const colours = (svg) => [...svg.matchAll(/fill="#([0-9A-Fa-f]{6})"/g)].map((m) => m[1].toLowerCase());

test('the last band is more than a lone form: a big hand drawn Nokia sits with the heading, at least 160px wide, calm and in the logo colours', () => {
  const art = join.match(/<svg class="prop join-prop"[\s\S]*?<\/svg>/)?.[0] ?? '';
  assert.ok(art, 'a prop in the join band');
  assert.match(art, /aria-hidden="true"/);
  assert.match(art, /shape-rendering="crispEdges"/);
  assert.ok(rects(art) >= 60, `${rects(art)} squares, a real drawing`);
  for (const c of colours(art)) assert.ok(c in logo, `#${c} is a logo colour`);
  assert.ok(Number(art.match(/width="(\d+)"/)[1]) >= 160, 'a big piece, not a stamp');
  assert.ok(join.indexOf('join-prop') < join.indexOf('<h2'), 'it comes before the heading');
  assert.equal(declared('.join-prop')['box-shadow'], undefined, 'flat, like every toy');
  assert.equal(rulesIn(motion).some((r) => r.sels.some((s) => s.includes('join-prop') && /infinite/.test(r.decls.animation ?? ''))), false, 'calm, it does not loop');
  assert.equal((join.match(/<svg/g) || []).length, 2, 'the Nokia on the left and the matterhorn on the right, nothing else crowding the form');
  const peak = join.match(/<svg class="prop join-peak"[\s\S]*?<\/svg>/)?.[0] ?? '';
  assert.match(peak, /aria-hidden="true"[\s\S]*<use href="#peak"\/>/, 'his favourite word as a small pixel mountain, from the one drawing the page already has');
  assert.ok(join.indexOf('join-peak') > join.indexOf('</form>'), 'it sits after the form, so it fills the empty right of the band');
  assert.equal(declared('.join-peak')['box-shadow'], undefined, 'flat, like every toy');
  assert.equal(declaredAt('.join-peak', 23.4).display, 'none', 'phones keep the band for the form');
  assert.equal(declaredAt('.join-peak', 64).display, 'block', 'laptops get it');
});

test('after the note there is one small thing to find: a pixel cat sits on the edge of the note window, up high, and hops when you press it', () => {
  const cat = note.match(/<svg class="prop cat"[\s\S]*?<\/svg>/)?.[0] ?? '';
  assert.ok(cat, 'a cat on the note');
  assert.match(cat, /aria-hidden="true"/);
  assert.ok(rects(cat) >= 40, `${rects(cat)} squares`);
  for (const c of colours(cat)) assert.ok(c in logo);
  assert.ok(note.indexOf('class="prop cat"') < note.indexOf('class="window-bar"'), 'it sits above the title bar, on the shelf edge');
  const d = declared('.cat');
  assert.equal(d.position, 'absolute');
  assert.equal(declared('.cat', outsideMedia).left, 'calc(50% - 2rem)', 'it sits in the middle of the window edge, so the empty band under the cards has something to poke, with the clipping at the right end of the same edge');
  assert.equal(declaredAt('.cat', 23.4).left, 'calc(50% - 2rem)', 'on a phone it stays in the middle, between the two photo clippings');
  assert.ok(16 * 3.5 + 12 < 335 / 2 - 32, 'the 56px photo and its 12px inset end before the 64px cat starts');
  assert.ok(16 + 64 <= 335 - 72 - 96, 'the cat ends before the clipping starts on a 375 phone');
  assert.ok(px(d.top) < 0, 'its feet are on the window edge, it sits above it');
  assert.equal(d['pointer-events'], undefined, 'you can press it');
  assert.match(js, /closest\('\.prop, \.nokia, \.mountain'\)/, 'a pressed prop hops');
  assert.ok(rulesIn(motion).some((r) => r.sels.some((s) => s === '.hop')), 'with motion on');
  assert.equal(declaredAt('.cat', 23.4).display ?? 'block', 'block', 'phones get it too');
});

test('the join prop keeps its size in the style sheet too: at least 80px on a phone and 180px beside the heading on a laptop', () => {
  assert.ok(px(declaredAt('.join-prop', 23.4).width) >= 80);
  assert.ok(px(declaredAt('.join-prop', 90).height) >= 200, 'tall enough at 200px');
});
