import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { css, html, offDesk, blocks } from './source.mjs';
import { declared, declaredAt } from './css.mjs';
import { flat, resolve, ratio } from './colour.mjs';

const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
const rem = (v) => parseFloat(v);
const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');

test('John 2026-12-23, cozy, not bright pink: the desk is a soft lavender (2026-12-26), window pages are warm white, and John 2026-12-27: frames are the Win98 gray and the bar at the bottom is plain white', () => {
  assert.deepEqual(resolve('var(--desk)'), [180, 191, 245], 'the desk is #B4BFF5');
  for (const sel of ['.tile-body', '.letter', '.legal .window-body', '.welcome-page']) assert.equal(declared(sel).background, 'var(--page)', `${sel} is a page`);
  assert.equal(declared('.welcome').background, 'var(--icy)', 'the welcome window has the same frame as the others');
  assert.equal(declared('.welcome-page', desk).background, undefined, 'and keeps its white page on the laptop');
  assert.deepEqual(resolve('var(--white)'), [255, 251, 245], 'the warm white is #FFFBF5');
  assert.deepEqual(resolve('var(--icy)'), [192, 192, 192], 'frames, menus and buttons are #C0C0C0');
  assert.equal(flat(declared('.taskbar').background), '#FFFFFF');
  assert.equal(declared('.taskbar', desk).background, undefined, 'the laptop bar stays the same white');
  assert.doesNotMatch(css + html, /class="film"|\.film\b|(?:warm|glow|grain|vignette)\.svg/, 'no wash or film lies over the windows');
});

test('John 2026-12-27: title bars run from navy to the notepad blue with white words that read as far as a title can reach, and links read on the white page and on the gray frame', () => {
  assert.equal(declared('.window-bar').background, 'linear-gradient(90deg,var(--glow),var(--glow-to))');
  for (const end of ['var(--glow)', 'color-mix(in srgb,var(--glow-to) 80%,var(--glow))']) assert.ok(ratio(resolve(declared('.window-name').color), resolve(end)) >= 4.5, `the window name on ${end}`);
  for (const under of ['var(--white)', 'var(--icy)']) assert.ok(ratio(resolve(declared('a').color), resolve(under)) >= 4.5, `a link on ${under}`);
});

test('pink is the small accent: the close box under the mouse, picked text, an error note and the ringing clock, and nothing else (John 2026-12-27: the start button is plain, like his picture, and a picked desk icon turns navy)', () => {
  const pinks = [...css.matchAll(/([^{};]+)\{[^{}]*var\(--pink\)/g)].map((m) => m[1].trim());
  const still = pinks.filter((sel) => /data-alarm=.?ringing/.test(sel));
  assert.equal(still.length, 1, 'John 2026-12-30: with reduced motion the clock just stays pink while it rings');
  assert.deepEqual(pinks.filter((sel) => !still.includes(sel)).sort(), ['::selection', '.form-note[data-state=error]', '.window-bar i:nth-of-type(3):hover', '0%,60%'].sort());
  assert.match(css, /@keyframes flash\{0%,60%\{--face:var\(--pink\)\}\}/);
  assert.equal(declared('.start').background, 'none');
  for (const icon of ['.desk-icon', '.desk-icons .toy']) {
    assert.equal(declared(`${icon}:is(:focus,.picked) span`).background, '#000080');
    assert.ok(ratio(resolve(declared(`${icon}:is(:focus,.picked) span`).color), resolve('#000080')) >= 4.5, 'the picked label reads on navy');
  }
  assert.match(css, /@media \(hover:hover\)\{[^@]*\.window-bar i:nth-of-type\(3\):hover\{color:var\(--ink\);background:var\(--pink\)\}/);
  assert.equal(declared('::selection').background, 'var(--pink)');
});

test('John 2026-12-23, "make the logo more prominent": his drawn wordmark (2026-12-27) is 3rem on a laptop, 2.5rem on a phone and 1.875rem on the tiniest one so it clears the switch, with the dark pen line around it that keeps it clear of the light desk', () => {
  assert.equal(declaredAt('.bubble-word', 20).height, '1.875rem');
  assert.equal(declaredAt('.bubble-word', 23.4).height, '2.5rem');
  assert.equal(declaredAt('.bubble-word', 60).height, '3rem');
  assert.match(declared('.bubble-word', desk).height, /^min\(3rem,/, 'on the laptop desk it stays 3rem unless the side strip is too thin for it');
  const pens = [...new Set(read('img/wordmark.svg').match(/#[0-9A-F]{6}/g))];
  assert.deepEqual(pens.sort(), ['#141C33', '#6086F2', '#FF9DB8'], 'blue letters, a pink shine and the dark pen line');
  assert.ok(ratio(resolve('#141C33'), resolve('var(--desk)')) >= 4.5 && ratio(resolve('#141C33'), resolve('var(--icy)')) >= 4.5, 'the line stands out on the desk and on the gray bar');
  assert.ok(rem(declared('.desk-icons', desk).top) * 16 >= 12 + 48 + 8, 'the desk icons start below the logo');
});

test('John 2026-12-23: every word that sits right on the dusky desk, or on the dimmed room photo behind the ask, holds 4.5 to 1', () => {
  const on = (sel, text = offDesk) => declared(sel, text).color;
  const deskBlue = resolve('var(--desk)');
  const words = {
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
  for (const sel of ['.see-how', '.privacy a']) assert.equal(declared(sel, offDesk).color, 'inherit', `${sel} is a link that takes the colour of the part it sits on`);
  const ask = declared('.tile-ask .tile-body');
  const [r, g, b, veil] = ask.background.match(/^linear-gradient\(rgb\((\d+) (\d+) (\d+)\/(\.\d+)\) 0 0\)/).slice(1).map(Number);
  const brightest = [r, g, b].map((c) => c * veil + 255 * (1 - veil));
  assert.ok(ratio(resolve(ask.color), brightest) >= 4.5, 'the ask reads even over a pure white spot in the photo');
  assert.equal(declared('.welcome').color, 'var(--words)', 'inside the laptop welcome window the words are navy, or cream in the dark');
  assert.equal(declared('.tile').color, 'var(--words)', 'and inside every room card');
});
