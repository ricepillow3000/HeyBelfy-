import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, offDesk, blocks } from './source.mjs';
import { declared, noPills } from './css.mjs';
import { faces, logo, art, resolve, ratio, grey, rootVars } from './colour.mjs';

const COZY = { sea: '#7f8fe0', peri: '#a9b4ee', edge: '#41498a', deep: '#34387f', indigo: '#120c9e', icy: '#c0c0c0', link: '#3c4697', ink: '#1f2347', pink: '#ffa9bf', white: '#fffbf5', desk: '#b4bff5', glow: '#000080', 'glow-to': '#1084d0' };
const EDGES = ['000000', 'dfdfdf', '808080', 'ffffff'];
const BAR = [...EDGES, 'c0c0c0', 'd0d0d0', 'f0f0f0', '5a5a5a', 'c2413b'];
const MENU = [...EDGES, '000080', '00207c'];
const menuRules = /^\s*\.start-menu(?![\w-])[^{}]*\{[^}]*\}/gm;
const barRules = /^\s*\.(?:taskbar|start|quick|speaker|grip|tray)(?!\w|-menu)[^{}]*\{[^}]*\}/gm;
const long = (v) => v.replace(/^#(\w)(\w)(\w)$/, '#$1$1$2$2$3$3');
const NIGHT = Object.values(declared(':root[data-mode=dark]')).filter((v) => /^#/.test(v)).map((v) => v.slice(1).toLowerCase());
const hexes = (text) => [...text.matchAll(/(?:#|%23)([0-9a-f]{6}|[0-9a-f]{3,4})(?![0-9a-z])/gi)].map((m) => (m[1].length === 6 ? m[1] : m[1].slice(0, 3).replace(/./g, '$&$&')).toLowerCase());
const artExceptLogoAndMainsRiveToyFallbacks = html.replace(/<span class="logo-body">[\s\S]*?<\/svg>\s*<\/span>/, '').replace(/<(?:svg|button type="button") class="toy [\s\S]*?<\/(?:svg|button)>/g, '');

test('John 2026-12-23: the page wears the cozy palette, not bright pink, and John 2026-12-27: his gray windows and navy to blue title bars: thirteen named colours, the four Win98 edge greys, and nothing else; the bar at the bottom and the start menu each have a short list of their own, small words are a darker blue so the Win98 font is easy to read, and the old logo blues stay only inside drawn pictures', () => {
  const root = declared(':root');
  assert.deepEqual(Object.fromEntries(Object.entries(root).filter(([, v]) => /^#/.test(v)).map(([k, v]) => [k.slice(2), v.toLowerCase()])), COZY, ':root names every palette colour and no other');
  const plain = Object.values(COZY).map((h) => h.slice(1));
  const drawn = [...plain, ...NIGHT, ...Object.keys(logo), ...art, 'dde2fc'];
  const pictures = /url\("data:image\/svg\+xml[^"]*"\)/g;
  const face = declared('.clock::before').background;
  assert.equal(face, 'var(--face,#DDE2FC)', 'the clock is filled with the light blue of his drawings');
  const styles = css.replace(/^\.google\{[^}]*\}/m, '').replace(pictures, '').replace(/\[(?:fill|stroke)="[^"]*"\]/g, '').replace(barRules, '').replace(menuRules, '').replace(face, '');
  const bar = css.match(barRules).join();
  const menu = css.match(menuRules).join().replace(/#0000(?![0-9a-f])/g, '');
  const peak = html.match(/<symbol id="peak"[\s\S]*?<\/symbol>/)[0];
  assert.ok(hexes(peak).includes('5661b6'), 'the mountain keeps the blue it was drawn in');
  const page = artExceptLogoAndMainsRiveToyFallbacks.replace(peak, peak.replace(/#5661B6/g, ''));
  for (const [name, text, allowed] of [['style.css', styles, [...plain, ...NIGHT, ...EDGES]], ['the bar at the bottom', bar, BAR], ['the start menu', menu, MENU], ['the pictures in style.css', css.match(pictures).join(), [...drawn, ...EDGES]], ['index.html', page.replace(/<svg[\s\S]*?<\/svg>/g, '').replace('data-dark="#3D4677"', ''), plain], ['the pictures in index.html', page.match(/<svg[\s\S]*?<\/svg>/g).join(), drawn]]) {
    assert.deepEqual([...new Set(hexes(text).filter((h) => !allowed.includes(h)))], [], `${name} uses a colour that is not in the palette`);
  }
});

test('John 2026-12-27, "I like the gray on that": the window frame is the one grey name; the old navy, mist and silver stay gone, and every other name is a blue, a pink, a warm light or ink (John 2026-12-12: buttons are an exact heyclicky copy, so pill rules alone are exempt)', () => {
  for (const old of ['25335c', '9fabcf']) assert.ok(!hexes(css).includes(old), `#${old} is still in style.css`);
  assert.doesNotMatch(css, /var\(--(navy|mist|silver|shade|black|haze|light)\)|--(navy|mist|silver|shade|black|haze|light):/, 'the grey names are gone');
  const [r, , b] = resolve('var(--page)');
  assert.ok(r > b, 'the page to read on leans warm, never cold');
  assert.deepEqual(rootVars().filter(([, value]) => grey(resolve(value))).map(([name]) => name), ['--icy'], 'only the window frame reads as grey');
  for (const [mix] of css.matchAll(/color-mix\((?:[^()]|\([^()]*\))*\)/g)) assert.ok(!grey(resolve(mix)), `${mix} reads as grey`);
  const rgbs = [...noPills().matchAll(/rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)/g)].map((m) => `${m[1]},${m[2]},${m[3]}`);
  assert.deepEqual(rgbs.filter((r) => !['255,255,255', '20,28,51', '255,169,191', '255,251,245', '52,56,127', '20,13,34'].includes(r)), [], 'see-through colours are the cream, the pink, the inks, and the dark purple of her shadow');
});

test('John 2026-12-27: title bars fade from the Win98 navy to the lighter blue, the footer is deep navy with cream words, and the bar at the bottom is flat white with black words on every screen', () => {
  assert.equal(declared('.window-bar').background, 'linear-gradient(90deg,var(--glow),var(--glow-to))');
  assert.equal(declared('.window-name').color, 'var(--name)');
  assert.deepEqual([declared('.foot', offDesk).background, declared('.foot', offDesk).color], ['var(--deep)', 'var(--white)']);
  assert.deepEqual([declared('.taskbar').background, declared('.taskbar').color], ['#fff', '#000']);
  assert.doesNotMatch(css.match(/^@media [\s\S]*?^\}/gm).join('\n'), /\.(?:taskbar|start|quick|tray)(?!\w|-menu)[^{}]*\{[^}]*(?:color|background)/, 'and no screen size paints it another way');
  assert.equal(declared('.credits a').color, 'var(--white)');
  assert.equal(declared('.foot a:focus-visible')['outline-color'], 'var(--white)', 'the focus ring on the dark footer links is white');
});

test('John 2026-12-27: frames, cards and buttons are one flat Win98 gray around a warm white page, and every edge is lit from the top left with the four Win98 greys', () => {
  assert.equal(declared('.window').background, 'var(--icy)', 'windows are flat gray');
  assert.equal(declared('.letter').background, 'var(--page)', 'the letter is a white sunk box');
  assert.equal(declared('.tile').background, 'var(--icy)', 'a card has the same gray frame');
  assert.equal(declared('.tile-body').background, 'var(--page)', 'with a white page inside to read on');
  assert.equal(declared('.glossy').background, 'linear-gradient(rgb(251,251,251) 0%,rgb(237,237,237) 42%,rgb(228,228,228) 100%)', 'every pill is white glass fading to a light grey, the heyclicky numbers (John 2026-12-12)');
  assert.equal(declared('.bevel').background, 'var(--icy)', 'every other button is a gray Win98 bevel');
  const root = declared(':root');
  for (const [edge, raised] of [['--bevel', true], ['--btn', true], ['--bevel-in', false], ['--btn-in', false]]) {
    const layers = [...root[edge].matchAll(/inset (-?)[12]px \1[12]px (#[0-9A-F]{6})/g)].map(([, minus, colour]) => ({ topLeft: !minus, colour }));
    assert.equal(layers.length, 4, edge);
    assert.deepEqual(layers.map((l) => l.colour.slice(1).toLowerCase()).filter((c) => !EDGES.includes(c)), [], `${edge} uses only the Win98 greys`);
    for (const l of layers) assert.equal(resolve(l.colour)[0] > resolve('var(--icy)')[0], l.topLeft === raised, `${edge}: ${l.colour} is on the right side of the light`);
  }
});

test('buttons wear one thin white gloss strip along the top inside edge, like the rim of the logo bubble', () => {
  assert.match(declared('.pill-shine').background, /^linear-gradient[(]rgba[(]255,255,255,[.]95[)]/);
});

test('every text colour reads on the colour behind it: 4.5 to 1, and 3 to 1 only for big bold words', () => {
  const pairs = [
    ['.window', '.window', 4.5],
    ['.window', '.letter', 4.5],
    ['.mood', '.window', 4.5],
    ['.tile', '.tile', 4.5],
    ['.tile', '.tile-body', 4.5],
    ['.say .soon', '.tile-body', 4.5],
    ['.chat dt', '.chat', 4.5],
    ['.chat time', '.chat', 4.5],
    ['.status', '.tile', 4.5],
    ['.meta', '.foot', 4.5],
    ['.tray-clock', '.taskbar', 4.5],
    ['.taskbar', '.taskbar', 4.5],
    ['.foot', '.foot', 4.5],
    ['.hero', '.hero', 4.5],
    ['.meet', '.meet', 4.5],
    ['.note', '.note', 4.5],
    ['.caption', '.window', 4.5],
    ['a', '.nav', 4.5],
    ['.founder span', '.window', 4.5],
  ];
  const own = (sel, prop) => { const v = declared(sel.split(',')[0], offDesk)[prop]; return v && long(v); };
  const back = (sel) => own(sel, 'background') ?? own(sel, 'background-color');
  for (const [text, behind, min] of pairs) {
    const fore = own(text, 'color');
    assert.ok(fore && back(behind), `${text} needs a colour and ${behind} a background`);
    const got = Math.min(...faces(back(behind)).map((face) => ratio(resolve(fore), face)));
    assert.ok(got >= min, `${text} ${fore} on ${back(behind)} is ${got.toFixed(2)}, want ${min}`);
  }
  assert.ok(ratio(resolve(declared('.window-name').color), resolve('color-mix(in srgb,var(--glow-to) 80%,var(--glow))')) >= 4.5, 'a window name, at the lightest blue it can reach (gradient-policy proves it stops there)');
  const ask = declared('.tile-ask .tile-body');
  const [tint, solid] = [ask.background.match(/rgb\((\d+) (\d+) (\d+)\//).slice(1).map(Number), +ask.background.match(/\/(\.\d+)\)/)[1]];
  assert.ok(ratio(resolve(ask.color), tint.map((v) => v * solid + 255 * (1 - solid))) >= 4.5, 'the ask reads even over the brightest spot of the room photo');
  const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
  assert.ok(ratio(resolve(declared('.welcome', desk).color), resolve(declared('.welcome-page').background)) >= 4.5, 'the laptop welcome window words on its white page');
});
