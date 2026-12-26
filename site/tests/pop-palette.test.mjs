import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { css, html, offDesk, blocks } from './source.mjs';
import { declared, declaredAt } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
const rem = (v) => parseFloat(v);
const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');

test('John 2026-12-23, cozy, not bright pink: the desk is a soft lavender (2026-12-26), window pages are warm white, frames and the taskbar are a soft icy cream', () => {
  assert.deepEqual(resolve('var(--desk)'), [180, 191, 245], 'the desk is #B4BFF5');
  for (const sel of ['.tile-body', '.letter', '.legal .window-body', '.welcome-page']) assert.equal(declared(sel).background, 'var(--page)', `${sel} is a page`);
  assert.equal(declared('.welcome', desk).background, 'var(--icy)', 'the welcome window has the same frame as the others');
  assert.equal(declared('.welcome-page', desk).background, undefined, 'and keeps its white page on the laptop');
  assert.deepEqual(resolve('var(--white)'), [255, 251, 245], 'the warm white is #FFFBF5');
  assert.deepEqual(resolve('var(--icy)'), [243, 233, 241], 'frames, menus and buttons are #F3E9F1');
  assert.equal(declared('.taskbar').background, 'var(--icy)');
  assert.equal(declared('.taskbar', desk).background, undefined, 'the laptop taskbar stays the same cream');
  assert.doesNotMatch(css + html, /class="film"|\.film\b|(?:warm|glow|grain|vignette)\.svg/, 'no wash or film lies over the windows');
});

test('John 2026-12-23: title bars run from deep blue to the edge blue with white words that read at both ends, and links read on the white page and on the frame', () => {
  assert.equal(declared('.window-bar').background, 'linear-gradient(90deg,var(--glow),var(--glow-to))');
  for (const end of ['var(--glow)', 'var(--glow-to)']) assert.ok(ratio(resolve(declared('.window-name').color), resolve(end)) >= 4.5, `the window name on ${end}`);
  for (const under of ['var(--white)', 'var(--icy)']) assert.ok(ratio(resolve(declared('a').color), resolve(under)) >= 4.5, `a link on ${under}`);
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

test('John 2026-12-23: every word that sits right on the dusky desk, or on the dimmed room photo behind the ask, holds 4.5 to 1', () => {
  const on = (sel, text = offDesk) => declared(sel, text).color;
  const deskBlue = resolve('var(--desk)');
  const words = {
    'the phone headline, line and legal words': on('.hero'),
    'the pitch section': on('.meet'),
    'the notes section': on('.note'),
    'the desk icon names': on('.desk-icon span', css),
  };
  for (const [what, colour] of Object.entries(words)) {
    assert.ok(colour, `${what} has a colour`);
    const got = ratio(resolve(colour), deskBlue);
    assert.ok(got >= 4.5, `${what}: ${colour} on the desk is ${got.toFixed(2)}`);
  }
  for (const sel of ['.hero-copy', 'h2', '.cue', '.capsule-line']) assert.equal(declared(sel, offDesk).color, undefined, `${sel} takes the colour of the part it sits on`);
  for (const sel of ['.see-alarm', '.privacy a']) assert.equal(declared(sel, offDesk).color, 'inherit', `${sel} is a link that takes the colour of the part it sits on`);
  const ask = declared('.tile-ask .tile-body');
  const [r, g, b, veil] = ask.background.match(/^linear-gradient\(rgb\((\d+) (\d+) (\d+)\/(\.\d+)\) 0 0\)/).slice(1).map(Number);
  const brightest = [r, g, b].map((c) => c * veil + 255 * (1 - veil));
  assert.ok(ratio(resolve(ask.color), brightest) >= 4.5, 'the ask reads even over a pure white spot in the photo');
  assert.equal(declared('.welcome', desk).color, 'var(--words)', 'inside the laptop welcome window the words are navy, or cream in the dark');
  assert.equal(declared('.tile').color, 'var(--words)', 'and inside every room card');
});
