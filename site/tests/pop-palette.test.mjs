import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { css, html, offDesk, blocks } from './source.mjs';
import { declared, declaredAt } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
const rem = (v) => parseFloat(v);
const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');

test('John 2026-12-23, "mix pink, white and navy to make it pop": the desk is Belfy blue, windows are white, frames and the laptop taskbar are a cool light lilac', () => {
  assert.deepEqual(resolve('var(--desk)'), [73, 86, 215], 'the desk is #4956D7');
  for (const sel of ['.letter', '.tile-body']) assert.equal(declared(sel).background, 'var(--white)', `${sel} is white`);
  assert.equal(declared('.welcome', desk).background, 'var(--white)', 'the welcome window is white');
  assert.deepEqual(resolve('var(--white)'), [248, 248, 255], 'still the Ghost White John picked, the cream came from the wash');
  assert.deepEqual(resolve('var(--icy)'), [233, 231, 243], 'frames, menus and buttons are #E9E7F3');
  assert.deepEqual(resolve(declared('.taskbar', desk).background), [233, 231, 243], 'the laptop taskbar is #E9E7F3');
  assert.doesNotMatch(declared('.film').background, /warm\.svg/, 'no cream wash over the white windows');
});

test('title bars run from navy to Belfy blue with white words, and a window you are not in is a soft lilac with dim navy words', () => {
  assert.equal(declared('.window-bar').background, 'linear-gradient(90deg,var(--ink),var(--deep),var(--edge))');
  const idle = declared('.inactive>.window-bar').background;
  assert.deepEqual(resolve(idle.match(/var\(--[\w-]+\)/)[0]), [195, 200, 228], 'the idle bar starts at #C3C8E4');
  assert.ok(ratio(resolve(declared('.inactive>.window-bar .window-name').color), resolve('var(--icy)')) >= 4.5);
  assert.ok(ratio(resolve(declared('.inactive>.window-bar .window-name').color), [195, 200, 228]) >= 4.5);
  assert.deepEqual(resolve(declared('a').color), [58, 70, 196], 'links are #3A46C4');
});

test('pink is the small accent: the laptop start button, a picked desk icon, the drawn close box under the mouse, the scroll thumb and picked text', () => {
  assert.match(declared('.taskbar .start', desk).background, /^var\(--pink\) url\(/);
  assert.equal(declared('.desk-icon:focus span').background, 'var(--pink)');
  assert.ok(ratio(resolve(declared('.desk-icon:focus span').color), resolve('var(--pink)')) >= 4.5, 'the picked label reads on pink');
  assert.match(css, /@media \(hover:hover\)\{[^@]*\.window-bar i:nth-of-type\(3\):hover\{background:var\(--pink\)\}/);
  assert.equal(declared('::selection').background, 'var(--pink)');
});

test('John 2026-12-23, "make the logo more prominent": a bigger sticker wordmark, 3rem on a laptop and 2.5rem on a phone', () => {
  assert.equal(declaredAt('.bubble-word', 22).height, '2.5rem');
  assert.equal(declaredAt('.bubble-word', 60).height, '3rem');
  assert.match(declared('.bubble-word', desk).height, /^min\(3rem,/, 'on the laptop desk it stays 3rem unless the side strip is too thin for it');
  assert.equal(declared('.bubble-word').filter, 'drop-shadow(3px 3px 0 var(--ink))');
  const mark = html.match(/<svg class="bubble-word"[\s\S]*?<\/svg>/)[0];
  assert.match(mark, /viewBox="-8 -8 556 166"/, 'room for the thick outline');
  assert.equal((mark.match(/<path class="glyph"/g) || []).length, 8, 'h e y b e l f y, drawn once');
  assert.deepEqual([...mark.matchAll(/stroke="(#\w+)" stroke-width="(\d+)"/g)].map((m) => `${m[1]} ${m[2]}`), ['#141C33 38', '#FFFFFF 30', '#6086F2 20', '#FF9DB8 5'], 'the whole word in navy, then white, then blue, so the outlines join into one sticker, then a pink shine');
  assert.match(mark, /<g stroke="#FF9DB8" stroke-width="5">(<path [^>]*\/>){8}<\/g><\/svg>$/, 'one shine per letter, on top');
  for (const page of ['privacy.html', 'terms.html']) assert.ok(read(page).includes(mark), `${page} wears the same wordmark`);
  assert.ok(rem(declared('.desk-icons', desk).top) * 16 >= 12 + 48 + 3 + 8, 'the desk icons start below the logo and its shadow');
});

test('every word that sits right on the blue desk holds 4.5 to 1', () => {
  const on = (sel, text = offDesk) => declared(sel, text).color;
  const deskBlue = resolve('var(--desk)');
  const words = {
    'the phone headline, line and legal words': on('.hero'),
    'the rooms heading and line': on('.meet'),
    'the notes footer line': on('.note'),
    'the sticker names': on('.gif::after', css),
  };
  for (const [what, colour] of Object.entries(words)) {
    assert.ok(colour, `${what} has a colour`);
    const got = ratio(resolve(colour), deskBlue);
    assert.ok(got >= 4.5, `${what}: ${colour} on the desk is ${got.toFixed(2)}`);
  }
  for (const sel of ['.hero-copy', 'h2', '.cue', '.capsule-line']) assert.equal(declared(sel, offDesk).color, undefined, `${sel} takes the colour of the part it sits on`);
  for (const sel of ['.see-alarm', '.privacy a']) assert.equal(declared(sel, offDesk).color, 'inherit', `${sel} is a link that takes the colour of the part it sits on`);
  const glow = [...read('img/glow.svg').matchAll(/stop-opacity="([\d.]+)"/g)].map((m) => Number(m[1]));
  const lift = (o) => deskBlue.map((c) => c + o * (255 - c));
  assert.ok(ratio(resolve('var(--white)'), lift(Math.max(...glow))) >= 4.5, `white words under the brightest spot of the overhead light, ${ratio(resolve('var(--white)'), lift(Math.max(...glow))).toFixed(2)}`);
  assert.equal(declared('.welcome', desk).color, 'var(--ink)', 'inside the laptop welcome window the words are navy again');
  assert.equal(declared('.tile').color, 'var(--ink)', 'and inside every room card');
});
