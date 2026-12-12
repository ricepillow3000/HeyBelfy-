import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { declaredAt, rulesIn } from './css.mjs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const js = read('app.js');
const rule = (sel) => (css.match(new RegExp(`(^|})\\s*${sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`, 'm')) || [])[2] || '';

test('no AI looking aero art anywhere', () => {
  assert.doesNotMatch(html, /win-aero|aero\.gif|class="aero/, 'John: remove the Frutiger Aero window');
  assert.doesNotMatch(css, /aero/, 'remove the aero styles');
});

test('glossy pills like heyclicky, built from their measured numbers with our own colours, without their image or code', () => {
  const b = rule('.glossy');
  assert.match(b, /border-radius:\s*999px/, 'pill shape');
  assert.match(b, /box-shadow:\s*0 10px 24px rgba\(20,28,51,\.12\)/, 'the soft lift');
  const shine = rule('.pill-shine');
  assert.match(shine, /border-radius:\s*999px/, 'the shine is a pill too');
  assert.match(shine, /pointer-events:\s*none/);
  assert.match(rule('.glossy.button-main'), /background:\s*linear-gradient\(color-mix\(in srgb,var\(--pink\) 25%/, 'the join pill is pink');
  assert.match(rule('.glossy'), /z-index:\s*0/, 'z-index:0 on .glossy keeps the layers inside the pill');
  assert.doesNotMatch(css, /\.(button|glossy)(-main)?:hover\s*\{/, 'hover with :not(:disabled) so a sending button stays still');
  assert.doesNotMatch(css, /btn-gloss|heyclicky\.com/, 'nothing taken from heyclicky');
  assert.match(rule('.glossy'), /gradient\(/, 'the multi stop gloss is on the pills');
});

test('a retro pixel cursor, with a pointing hand on links', () => {
  assert.match(rule('body'), /cursor:\s*url\("data:image\/svg\+xml[^"]+"\)\s*\d+\s+\d+,\s*auto/, 'pixel arrow cursor on the page');
  assert.match(css, /a,\s*button,\s*\.button\s*{[^}]*cursor:\s*url\("data:image\/svg\+xml[^"]+"\)\s*\d+\s+\d+,\s*pointer/, 'pixel hand on things you can click');
});

test('HB-44 r8: the heyclicky-like pieces are gone from the desk: no kaomoji boxes, no hello my name is tags, no trash, no folder, no recycle bin', () => {
  for (const gone of ['class="deco"', 'class="kao"', 'hello my name is', 'sticker-top', 'react-trash', 'react-folder', 'class="side bin"', 'recycle']) assert.ok(!html.includes(gone), `${gone} is still in the page`);
  for (const sel of ['.deco', '.kao', '.sticker', '.bin', '.react-trash', '.react-folder']) assert.deepEqual(rulesIn().filter((r) => r.sels.some((s) => s.startsWith(sel))).map((r) => r.sels.join()), [], `${sel} still has css`);
});

test('the hero keeps John\'s own pieces at its edges: the Nokia time capsule, the matterhorn ', () => {
  const hero = html.slice(html.indexOf('<section class="hero"'), html.indexOf('<section class="meet"'));
  for (const kept of ['class="bevel nokia"', 'class="bevel mountain"']) assert.ok(hero.includes(kept), kept);
  assert.match(js, /svg\.float/, 'the pixel toys use the one drag code');
  assert.match(js, /rive\/desk\.riv/, 'and the Rive desk toys are back, as on main');
  assert.doesNotMatch(html, /john-cat|godot-dec9|cat\.jpg|godot\.png|<figure[^>]*photo-slot|whiteboard|godot-note/i, 'no placeholder for photos that are not here, and the whiteboard and Godot note are cut');
});

test('on a laptop every hero piece sits in the margin beside the column, hugging its edge by the same gutter, so the middle is only words, the bubble and the pills', () => {
  const gutter = 'max(1.5rem,calc(50% - 34rem))';
  assert.equal(declaredAt('.hero', 90)['--gutter'], gutter);
  assert.equal(declaredAt('.capsule', 90)['--mx'], 'var(--gutter)', 'the matterhorn and its sticker');
  assert.equal(declaredAt('.nokia', 90).right, 'var(--gutter)');
  assert.equal(declaredAt('.nokia-note', 90).right, 'var(--gutter)');
  assert.ok(parseFloat(gutter.match(/- ([\d.]+)rem/)[1]) >= 30, 'the gutter sits outside the 20rem half of the text line plus a 6rem piece, so no piece lands on the words');
  assert.equal(declaredAt('.nokia-note', 90)['white-space'], 'nowrap', 'on a laptop the Nokia words are one line, never an awkward wrap');
  assert.equal(declaredAt('.nokia-note', 90).width, 'max-content');
});

test('the browser never starts its own picture drag on a clipping photo, so the page drag keeps getting its pointer events, and every toy and clipping shows a focus ring and eases only with motion', () => {
  const imgs = [...html.matchAll(/<img class="clip"[^>]*>/g)].map((m) => m[0]);
  assert.equal(imgs.length, 3);
  for (const img of imgs) assert.match(img, /draggable="false"/, img);
  const rules = rulesIn();
  for (const sel of ['.stick:focus-visible', '.belfy-px:focus-visible']) assert.ok(rules.some((r) => r.sels.includes(sel) && (r.decls.outline || r.decls['box-shadow'])), `${sel} shows a ring`);
  const plain = css.replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/, '');
  assert.doesNotMatch(plain, /\.(float|mountain)[^{]*\{[^}]*transition:(?!none)/, 'a toy and the matterhorn only ease with motion allowed');
  assert.match(css, /prefers-reduced-motion:no-preference\)\{[\s\S]*?\.float,\.mountain\{transition:transform \.12s ease-out\}/, 'with motion on, a dropped piece glides');
  const wide = css.match(/@media \(min-width:80rem\)\{[\s\S]*?\n\}\n/)[0];
  const showsToys = (text) => rulesIn(text).some((r) => r.sels.includes('.toy') && r.decls.display === 'block');
  assert.equal(showsToys(css.replace(wide, '')), false, 'the toys only show from 80rem up');
  assert.ok(showsToys(wide.replace(/^@media[^{]*\{/, '')), 'and they do show there');
});

test('a clipping hops when pressed: the hop is not overridden by its fade-in, and a toy has a ring and 44px of target', () => {
  assert.match(css, /\.stick\.hop\{animation:hop \.45s steps\(4,start\)\}/, 'the hop beats the stick-on fade');
  assert.match(css, /\.toy:focus-visible\{outline:3px solid var\(--ink\)/, 'a toy shows a ring');
  assert.match(js, /\}, \[stick\]\);/, 'the clipping player wakes on its stick, since its canvas takes no pointer');
});
