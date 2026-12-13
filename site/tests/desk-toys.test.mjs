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

test('glossy pills built from numbers only, without any outside image or code', () => {
  const b = rule('.glossy');
  assert.match(b, /border-radius:\s*999px/, 'pill shape');
  assert.match(b, /box-shadow:\s*0 10px 24px rgba[(]0,0,0,[.]12[)]/, 'the soft lift');
  assert.match(rule('.glossy.button-main,.glossy.nav-join,.glossy.join-now'), /border-color:\s*rgb[(]34,24,152[)]/, 'the joins are the aqua pill');
  assert.doesNotMatch(css, /[.](button|glossy)(-main)?:hover\s*[{]/, 'hover with :not(:disabled) so a sending button stays still');
  assert.doesNotMatch(css, /btn-gloss|heyclicky\.com/, 'nothing taken from anyone else');
  assert.match(rule('.glossy'), /gradient[(]/, 'a white to light grey gloss on the pills');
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
  assert.doesNotMatch(js, /svg\.float|rive\/desk\.riv/, 'no desk toy code or file until the toy ring ticket brings them back');
  assert.doesNotMatch(html, /john-cat|godot-dec9|cat\.jpg|godot\.png|<figure[^>]*photo-slot|whiteboard|godot-note/i, 'no placeholder for photos that are not here, and the whiteboard and Godot note are cut');
});

test('John, 2026-12-12: on a laptop the hero is the phone composition scaled up, the two tiles hug Belfy in one row and the desk toys are not in it', () => {
  const hero = declaredAt('.hero', 90);
  assert.equal(hero['--tw'], 'calc(var(--belfy) * .79)', 'the tile is 0.79 of Belfy wide, as on the phone');
  assert.equal(hero['--th'], 'calc(var(--belfy) * .62)', 'and 0.62 tall');
  assert.equal(declaredAt('.capsule', 90)['--mx'], 'calc(50% - var(--belfy) * 1.57)', 'half Belfy, a 0.28 gap and a tile from the middle');
  assert.equal(declaredAt('.capsule', 90)['--my'], 'calc(var(--belfy) * .47)', 'the tiles hang from the same spot on her as on the phone');
  assert.equal(declaredAt('.nokia-note', 90).left, 'max(calc(100% - var(--mx) - var(--tw) / 2),calc(50% + var(--belfy) / 2 + .5rem + 7.1rem))', 'the label sits right above the Nokia, centred on its middle, never nearer Belfy than its own half width');
  assert.equal(declaredAt('.nokia-note', 90).translate, '-50% 0', 'one line, hanging evenly over both sides of the tile');
  assert.doesNotMatch(html, /class="toy /, 'no desk toys in the hero until the toy ring ticket');
  assert.doesNotMatch(css, /\.toy\b|\.float\b/, 'and no css for them');
});

test('the browser never starts its own picture drag on a clipping photo, so the page drag keeps getting its pointer events, and every clipping shows a focus ring and eases only with motion', () => {
  const imgs = [...html.matchAll(/<img class="clip"[^>]*>/g)].map((m) => m[0]);
  assert.equal(imgs.length, 3);
  for (const img of imgs) assert.match(img, /draggable="false"/, img);
  const rules = rulesIn();
  for (const sel of ['.stick:focus-visible', '.belfy-px:focus-visible']) assert.ok(rules.some((r) => r.sels.includes(sel) && (r.decls.outline || r.decls['box-shadow'])), `${sel} shows a ring`);
  const plain = css.replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/, '');
  assert.doesNotMatch(plain, /\.mountain[^{]*\{[^}]*transition:(?!none)/, 'the matterhorn only eases with motion allowed');
  assert.match(css, /prefers-reduced-motion:no-preference\)\{[\s\S]*?\.mountain\{transition:transform \.12s ease-out\}/, 'with motion on, a dropped matterhorn glides');
});

test('a clipping hops when pressed: the hop is not overridden by its fade-in, and the clipping player wakes on its stick', () => {
  assert.match(css, /[.]stick[.]hop[{]animation:stick-on [^}]*,hop [.]45s steps[(]4,start[)][}]/, 'the hop runs beside the fade-in, never in place of it');
  assert.match(js, /\}, \[stick\]\);/, 'the clipping player wakes on its stick, since its canvas takes no pointer');
});
