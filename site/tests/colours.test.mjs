import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, offDesk, blocks } from './source.mjs';
import { declared, noPills } from './css.mjs';
import { faces, logo, art, resolve, ratio, grey, rootVars } from './colour.mjs';

const COZY = { sea: '#7f8fe0', peri: '#a9b4ee', edge: '#5661b6', deep: '#34387f', indigo: '#120c9e', icy: '#f3e9f1', link: '#414ca0', ink: '#1f2347', pink: '#ffa9bf', idle: '#d3d8f8', white: '#fffbf5', desk: '#b4bff5' };
const NIGHT = Object.values(declared(':root[data-mode=dark]')).filter((v) => /^#/.test(v)).map((v) => v.slice(1).toLowerCase());
const hexes = (text) => [...text.matchAll(/(?:#|%23)([0-9a-f]{6})(?![0-9a-z])/gi)].map((m) => m[1].toLowerCase());
const artExceptLogoAndMainsRiveToyFallbacks = html.replace(/<span class="logo-body">[\s\S]*?<\/svg>\s*<\/span>/, '').replace(/<(?:svg|button type="button") class="toy [\s\S]*?<\/(?:svg|button)>/g, '');

test('John 2026-12-23: the page wears the cozy palette, not bright pink: twelve named colours, nothing else; the old logo blues stay only inside drawn pictures', () => {
  const root = declared(':root');
  assert.deepEqual(Object.fromEntries(Object.entries(root).filter(([, v]) => /^#/.test(v)).map(([k, v]) => [k.slice(2), v.toLowerCase()])), COZY, ':root names every palette colour and no other');
  const plain = Object.values(COZY).map((h) => h.slice(1));
  const drawn = [...plain, ...NIGHT, ...Object.keys(logo), ...art, 'dde2fc'];
  const pictures = /url\("data:image\/svg\+xml[^"]*"\)/g;
  const styles = css.replace(/^\.google\{[^}]*\}/m, '').replace(pictures, '').replace(/\[(?:fill|stroke)="[^"]*"\]/g, '');
  const page = artExceptLogoAndMainsRiveToyFallbacks;
  for (const [name, text, allowed] of [['style.css', styles, [...plain, ...NIGHT]], ['the pictures in style.css', css.match(pictures).join(), drawn], ['index.html', page.replace(/<svg[\s\S]*?<\/svg>/g, '').replace('data-dark="#3D4677"', ''), plain], ['the pictures in index.html', page.match(/<svg[\s\S]*?<\/svg>/g).join(), drawn]]) {
    assert.deepEqual([...new Set(hexes(text).filter((h) => !allowed.includes(h)))], [], `${name} uses a colour that is not in the palette`);
  }
});

test('no grey anywhere: the old navy, mist and silver are gone, and every colour is a blue, a pink, a warm light, cream or ink (John 2026-12-12: buttons are an exact heyclicky copy, so pill rules alone are exempt; John 2026-12-23: the soft cream he picked for the window faces is warm, so it is not grey)', () => {
  for (const old of ['25335c', '9fabcf']) assert.ok(!hexes(css).includes(old), `#${old} is still in style.css`);
  assert.doesNotMatch(css, /var\(--(navy|mist|silver|shade|black|haze|light)\)|--(navy|mist|silver|shade|black|haze|light):/, 'the grey names are gone');
  const [r, , b] = resolve('var(--icy)');
  assert.ok(r > b, 'the cream leans warm, never cold');
  for (const [name, value] of rootVars()) if (!['--icy', '--hover'].includes(name)) assert.ok(!grey(resolve(value)), `${name}:${value} reads as grey`);
  for (const [mix] of css.matchAll(/color-mix\((?:[^()]|\([^()]*\))*\)/g)) if (mix !== declared(':root')['--hover']) assert.ok(!grey(resolve(mix)), `${mix} reads as grey`);
  const rgbs = [...noPills().matchAll(/rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)/g)].map((m) => `${m[1]},${m[2]},${m[3]}`);
  assert.deepEqual(rgbs.filter((r) => !['255,255,255', '20,28,51', '255,169,191', '255,251,245', '52,56,127', '45,40,104', '36,28,72', '20,13,34'].includes(r)), [], 'see-through colours are the cream, the pink, the inks, and the dark purples of the room for her glass and its shadow');
});

test('John 2026-12-23: title bars fade from the deep navy to the edge blue, the footer is deep navy with cream words, and the bar at the bottom is flat cream with ink words on every screen', () => {
  assert.equal(declared('.window-bar').background, 'linear-gradient(90deg,var(--glow),var(--glow-to))');
  assert.equal(declared('.window-name').color, 'var(--name)');
  assert.deepEqual([declared('.foot', offDesk).background, declared('.foot', offDesk).color], ['var(--deep)', 'var(--white)']);
  assert.deepEqual([declared('.taskbar').background, declared('.taskbar').color], ['var(--icy)', 'var(--words)']);
  assert.equal(declared('.credits a').color, 'var(--white)');
  assert.equal(declared('.foot a:focus-visible')['outline-color'], 'var(--white)', 'the focus ring on the dark footer links is white');
});

test('frames, cards, tabs and buttons are soft cream with a bevel built from white and the cozy blues (John 2026-12-23: cozy, so the cards match the window faces)', () => {
  assert.equal(declared('.window').background, 'linear-gradient(var(--page),var(--icy))', 'windows run from white down to the ice, never darker');
  assert.equal(declared('.letter').background, 'var(--page)', 'the letter is a white sunk box');
  assert.equal(declared('.tile').background, 'var(--icy)', 'a card is a matte cream frame');
  assert.equal(declared('.tile-body').background, 'var(--page)', 'with a white page inside to read on');
  assert.equal(declared('.glossy').background, 'linear-gradient(rgb(251,251,251) 0%,rgb(237,237,237) 42%,rgb(228,228,228) 100%)', 'every pill is white glass fading to a light grey, the heyclicky numbers (John 2026-12-12)');
  assert.equal(declared('.bevel').background, 'var(--icy)', 'every other button is an icy Win98 bevel');
  const root = declared(':root');
  for (const edge of ['--bevel', '--bevel-in']) assert.ok(!/ink|navy|shade|black/.test(root[edge]), `${edge} has no dark grey layer`);
  assert.match(root['--bevel'], /var\(--edge\)/);
  assert.match(root['--bevel'], /var\(--high\)/);
  assert.match(root['--bevel'], /var\(--peri\)/);
});

test('buttons wear one thin white gloss strip along the top inside edge, like the rim of the logo bubble', () => {
  assert.match(declared('.pill-shine').background, /^linear-gradient[(]rgba[(]255,255,255,[.]95[)]/);
});

test('every text colour reads on the colour behind it: 4.5 to 1, and 3 to 1 only for big bold words', () => {
  const pairs = [
    ['.window', '.window', 4.5],
    ['.window-name', '.window-bar', 4.5],
    ['.window', '.letter', 4.5],
    ['.mood', '.window', 4.5],
    ['.tile', '.tile', 4.5],
    ['.tile', '.tile-body', 4.5],
    ['.say .soon', '.tile-body', 4.5],
    ['.chat dt', '.chat', 4.5],
    ['.chat time', '.chat', 4.5],
    ['.status', '.tile', 4.5],
    ['.meta', '.foot', 4.5],
    ['.clock', '.clock', 4.5],
    ['.taskbar', '.taskbar', 4.5],
    ['.foot', '.foot', 4.5],
    ['.hero', '.hero', 4.5],
    ['.meet', '.meet', 4.5],
    ['.note', '.note', 4.5],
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
  const ask = declared('.tile-ask .tile-body');
  const [tint, solid] = [ask.background.match(/rgb\((\d+) (\d+) (\d+)\//).slice(1).map(Number), +ask.background.match(/\/(\.\d+)\)/)[1]];
  assert.ok(ratio(resolve(ask.color), tint.map((v) => v * solid + 255 * (1 - solid))) >= 4.5, 'the ask reads even over the brightest spot of the room photo');
  const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
  assert.ok(ratio(resolve(declared('.welcome', desk).color), resolve(declared('.welcome-page').background)) >= 4.5, 'the laptop welcome window words on its white page');
});
