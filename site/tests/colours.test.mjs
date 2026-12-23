import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, offDesk, blocks } from './source.mjs';
import { declared, strays, noPills } from './css.mjs';
import { faces, logo, art, resolve, ratio, grey, rootVars } from './colour.mjs';

const hexes = (text) => [...text.matchAll(/(?:#|%23)([0-9a-f]{6})(?![0-9a-z])/gi)].map((m) => m[1].toLowerCase());
const artExceptLogoAndMainsRiveToyFallbacks = html.replace(/<span class="logo-body">[\s\S]*?<\/svg>\s*<\/span>/, '').replace(/<(?:svg|button type="button") class="toy [\s\S]*?<\/(?:svg|button)>/g, '');

test('the page colours are exactly the ones measured from the logo plus the 2026-12-23 pop palette, nothing else; the old ice blue stays only in the pixel art', () => {
  const root = declared(':root');
  const named = Object.fromEntries(Object.entries(logo).map(([h, n]) => [n, root[`--${n}`]?.toLowerCase()]));
  assert.deepEqual(named, Object.fromEntries(Object.entries(logo).map(([h, n]) => [n, n === 'white' ? '#f8f8ff' : `#${h}`])), ':root names every palette colour');
  for (const [name, text] of [['style.css', css], ['index.html', artExceptLogoAndMainsRiveToyFallbacks]]) {
    assert.deepEqual([...new Set(hexes(text).filter((h) => !(h in logo) && h !== 'f8f8ff' && !art.includes(h)))], [], `${name} uses a colour that is not in the logo`);
  }
});

test('no grey anywhere: the old navy, mist and silver are gone, and every colour is a blue, a pink, white or ink (John 2026-12-12: buttons are an exact heyclicky copy, so pill rules alone are exempt)', () => {
  for (const old of ['25335c', '9fabcf']) assert.ok(!hexes(css).includes(old), `#${old} is still in style.css`);
  assert.doesNotMatch(css, /var\(--(navy|mist|silver|shade|black|haze|light)\)|--(navy|mist|silver|shade|black|haze|light):/, 'the grey names are gone');
  for (const [name, value] of rootVars()) assert.ok(!grey(resolve(value)), `${name}:${value} reads as grey`);
  for (const [mix] of css.matchAll(/color-mix\((?:[^()]|\([^()]*\))*\)/g)) assert.ok(!grey(resolve(mix)), `${mix} reads as grey`);
  const rgbs = [...noPills().matchAll(/rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/g)].map((m) => `${m[1]},${m[2]},${m[3]}`);
  assert.deepEqual(rgbs.filter((r) => !['255,255,255', '20,28,51', '255,157,184', '18,12,158', '35,32,122'].includes(r)), [], 'see-through colours are logo colours too');
});

test('title bars run from navy through deep indigo to the edge blue, the taskbar and the footer are the logo background with white text', () => {
  assert.equal(declared('.window-bar').background, 'linear-gradient(90deg,var(--ink),var(--deep),var(--edge))', 'John 2026-12-23: navy on the left fading to Belfy blue, through the deep indigo so each step stays gentle');
  assert.equal(declared('.window-name').color, 'var(--white)');
  for (const sel of ['.taskbar', '.foot']) {
    assert.match(declared(sel, offDesk).background, sel === '.taskbar' ? /^linear-gradient\(var\(--edge\) 50%,var\(--indigo\) 50%\)$/ : /^var\(--indigo\)$/, `${sel} sits on the logo background`);
    assert.equal(declared(sel, offDesk).color, 'var(--white)', `${sel} text is white on a phone and a tablet. John 2026-12-22, "mimic the menu bar bottom left": the laptop desk gets a flat icy Win98 bar instead`);
  }
  assert.equal(declared('.credits a').color, 'var(--white)');
  assert.equal(declared('.foot a:focus-visible')['outline-color'], 'var(--white)', 'the focus ring on the dark footer links is white');
});

test('frames, cards, tabs and buttons are icy blue with a bevel built from white and the logo blues', () => {
  assert.equal(declared('.window').background, 'linear-gradient(var(--white),var(--icy))', 'windows run from white down to the ice, never darker');
  assert.equal(declared('.letter').background, 'var(--white)', 'the letter is a white sunk box');
  assert.equal(declared('.tile').background, 'var(--white)', 'a card is a matte white or ice face');
  assert.equal(declared('.glossy').background, 'linear-gradient(rgb(251,251,251) 0%,rgb(237,237,237) 42%,rgb(228,228,228) 100%)', 'every pill is white glass fading to a light grey, the heyclicky numbers (John 2026-12-12)');
  assert.equal(declared('.bevel').background, 'var(--icy)', 'every other button is an icy Win98 bevel');
  const root = declared(':root');
  for (const edge of ['--bevel', '--bevel-in']) assert.ok(!/ink|navy|shade|black/.test(root[edge]), `${edge} has no dark grey layer`);
  assert.match(root['--bevel'], /var\(--edge\)/);
  assert.match(root['--bevel'], /var\(--white\)/);
  assert.match(root['--bevel'], /var\(--peri\)/);
});

test('buttons wear one thin white gloss strip along the top inside edge, like the rim of the logo bubble', () => {
  assert.match(declared('.pill-shine').background, /^linear-gradient[(]rgba[(]255,255,255,[.]95[)]/);
  assert.deepEqual(strays(), [], 'gradients only on windows, title bars, the taskbar, the glass lines and the pills');
});

test('every text colour reads on the colour behind it: 4.5 to 1, and 3 to 1 only for big bold words', () => {
  const pairs = [
    ['.window', '.window', 4.5],
    ['.window-name', '.window-bar', 4.5],
    ['.window', '.letter', 4.5],
    ['.mood', '.window', 4.5],
    ['.status', '.tile', 4.5],
    ['.status', '.tile-cheer', 4.5],
    ['.meta', '.foot', 4.5],
    ['.clock', '.clock', 4.5],
    ['.taskbar', '.taskbar', 4.5],
    ['.foot', '.foot', 4.5],
    ['.hero', '.hero', 4.5],
    ['.meet', '.meet', 4.5],
    ['.note', '.note', 4.5],
    ['.gif::after', '.hero', 4.5],
    ['.caption', '.window', 4.5],
    ['a', '.nav', 4.5],
    ['.founder span', '.window', 4.5],
  ];
  const own = (sel, prop) => declared(sel.split(',')[0], offDesk)[prop];
  const back = (sel) => own(sel, 'background') ?? own(sel, 'background-color');
  for (const [text, behind, min] of pairs) {
    const fore = own(text, 'color');
    assert.ok(fore && back(behind), `${text} needs a colour and ${behind} a background`);
    const got = Math.min(...faces(back(behind)).map((face) => ratio(resolve(fore), face)));
    assert.ok(got >= min, `${text} ${fore} on ${back(behind)} is ${got.toFixed(2)}, want ${min}`);
  }
  const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
  assert.ok(ratio(resolve(declared('.welcome', desk).color), resolve(declared('.welcome-page').background)) >= 4.5, 'the laptop welcome window words on its white page');
});
