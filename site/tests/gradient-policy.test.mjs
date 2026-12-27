import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { css, offDesk } from './source.mjs';
import { declared, gradientRules, gradients, strays, SCAN, looseGradients } from './css.mjs';
import { flat, palette, resolve, ratio, lum } from './colour.mjs';

const NAMES = new Set(['sea', 'peri', 'edge', 'deep', 'indigo', 'icy', 'ink', 'pink', 'white', 'page', 'glow', 'glow-to']);
const WASHES = ['.stage::before background', '.tile-ask .tile-body background', '.belfy-px::after background'];
const SLASH = '.speaker[aria-pressed=false] background';
const GRID = ['.tile-body::after', '.letter::after', '.legal .window-body::after', '.gallery .note-pages::after', '.welcome-page::after'];
const CUTOUT = `${GRID.join()} mask`;
const REACH = 80;
const stops = (value) => [...value.matchAll(/color-mix\(in srgb,var\(--[\w-]+\) \d+%,var\(--[\w-]+\)\)|var\(--[\w-]+\)/g)].map((m) => m[0]);

test('John 2026-12-27: soft gradients are allowed only on title bars, plus three that put Belfy in a real room: her shadow on the carpet, the same shadow under each little Belfy and the wash over the room photo; windows are flat gray, her glass is gone, one hard red line crosses out the sound dish when it is off, and a solid cutout keeps the notepad grid on its edges', () => {
  assert.deepEqual(strays(), [CUTOUT, ...WASHES, SLASH], 'a gradient anywhere else is a stray');
  const where = new Set(gradientRules().flatMap((g) => g.sels));
  assert.deepEqual([...where].sort(), ['.window-bar', '.stage::before', '.tile-ask .tile-body', '.belfy-px::after', '.speaker[aria-pressed=false]', ...GRID].sort(), 'the title bars, the three washes, the line over the dish and the cutout of the grid');
  assert.deepEqual(SCAN, [], 'the tape effect is gone');
  for (const sel of ['.bevel', '.button', '.window', '.tile', 'body', '.hero', '.taskbar', '.start', '.tray', '.drawn', '.google', '.mode-switch', '.meet', '.note', '.foot', 'input']) {
    assert.equal(/gradient\(/.test(declared(sel).background ?? ''), false, `${sel} stays flat`);
    assert.equal(/gradient\(/.test(declared(sel)['background-image'] ?? ''), false, `${sel} stays flat`);
  }
  assert.deepEqual(gradientRules().map((g) => gradients(g.value).length), gradientRules().map((g) => (`${g.sels.join()} ${g.prop}` === CUTOUT ? 4 : 1)), 'every rule holds one gradient, and the cutout holds its four strips');
  assert.equal(gradients(css).length, gradientRules().length + 3, 'no gradient hides in a keyframe, a media query or a pseudo element');
});

test('John 2026-12-27: the cutout of the notepad grid is four solid strips that never fade, so it only picks where the grid shows and paints nothing', () => {
  for (const sel of GRID) {
    const { mask, background } = declared(sel);
    assert.equal(mask.replaceAll('linear-gradient(#000 0 0)', 'solid'), 'solid 100% 0/18px 100% no-repeat,solid 0 100%/100% 18px no-repeat,solid 0 0/2px 100% no-repeat,solid 0 0/100% 2px no-repeat', sel);
    assert.doesNotMatch(background, /gradient\(/, sel);
  }
});

test('John 2026-12-27: the line over the sound dish is a real line, not a fade: every colour change is a hard edge, and the red stands out on the white bar and on the blue one in dark mode', () => {
  const [, line] = declared('.speaker[aria-pressed=false]').background.match(/^linear-gradient\(to top right,(.+)\) 50%\/1\.25rem 1\.25rem no-repeat$/);
  assert.equal(line, '#0000 calc(50% - 1px),var(--mute) 0 calc(50% + 1px),#0000 0', 'clear, two pixels of red, clear, and a 0 stop means no fading in between');
  assert.deepEqual(['light', 'dark'].map((mode) => [flat('var(--mute)', palette(mode)), flat(declared('.taskbar').background, palette(mode))]), [['#C2413B', '#FFFFFF'], ['#FF8A80', '#4A5488']]);
  for (const mode of ['light', 'dark']) assert.ok(ratio(resolve('var(--mute)', palette(mode)), resolve(declared('.taskbar').background, palette(mode))) >= 3, `easy to see in ${mode} mode`);
});

test('every gradient is linear or radial, two or three stops, in palette colours only, and so gentle that neighbours stay under 2.5 to 1, apart from the navy to blue title bar John picked off the notepad (2026-12-27)', () => {
  const plain = gradientRules().filter((r) => ![CUTOUT, ...WASHES, SLASH].includes(`${r.sels.join()} ${r.prop}`));
  assert.ok(plain.length >= 1);
  for (const g of plain) {
    assert.match(g.value, /^(linear|radial)-gradient\(/, `${g.sels}`);
    assert.equal(g.prop, 'background');
    const list = stops(g.value);
    assert.ok(list.length >= 2 && list.length <= 3, `${g.sels} has ${list.length} stops`);
    for (const s of list) {
      const names = [...s.matchAll(/var\(--([\w-]+)\)/g)].map((m) => m[1]);
      assert.ok(names.length && names.every((n) => NAMES.has(n)), `${g.sels}: ${s} is a palette colour`);
    }
    assert.doesNotMatch(g.value, /(\brgb\(|rgba|hsl|#|transparent|conic|repeating)/, `${g.sels}: no outside colours`);
    if (g.sels.join() === '.window-bar') continue;
    for (let i = 1; i < list.length; i++) assert.ok(ratio(resolve(list[i - 1]), resolve(list[i])) < 2.5, `${g.sels}: stops ${i - 1} and ${i} are gentle`);
  }
  assert.doesNotMatch(css, /(conic|repeating-radial)-gradient/);
  assert.doesNotMatch(css, /repeating-linear-gradient/, 'no straight-repeat scanlines');
});

test('John 2026-12-23: the three washes are each one colour that only fades, so they look like light and shade, and the ask stays easy to read over the photo', () => {
  const fades = (sel) => [...declared(sel).background.matchAll(/rgb\((\d+) (\d+) (\d+)\/([\d.]+)\)/g)].map(([, r, g, b, a]) => ({ colour: [+r, +g, +b], strength: +a }));
  const deep = resolve('var(--deep)');
  for (const [sel, darkest] of [['.stage::before', 'var(--ink)'], ['.belfy-px::after', 'var(--edge)']]) {
    const [near, far] = fades(sel);
    assert.deepEqual(near.colour, far.colour, sel);
    assert.ok(lum(near.colour) < lum(resolve(darkest)) && far.strength === 0, `${sel}: a dark shadow on its own room, the photo or the light drawings, that fades to nothing`);
  }
  const [wash] = fades('.tile-ask .tile-body');
  assert.deepEqual(wash.colour, deep);
  const brightest = wash.colour.map((c) => c * wash.strength + 255 * (1 - wash.strength));
  assert.ok(ratio(resolve(declared('.tile-ask .tile-body').color), brightest) >= 4.5, 'the words read even over the brightest spot a photo can have');
});

test('John 2026-12-27: title bars fade from navy to the notepad blue, windows are one flat gray, and the bottom bar is one flat white on phones too', () => {
  assert.equal(declared('.window-bar').background, 'linear-gradient(90deg,var(--glow),var(--glow-to))');
  assert.equal(flat(declared('.taskbar', offDesk).background), '#FFFFFF');
  assert.equal(declared('.window').background, 'var(--icy)');
  assert.equal(declared('.window-bar')['box-shadow'], undefined, 'a Win98 bar has no glass line over the top');
});

test('John 2026-12-27: words on the title bars, the gray windows and the white bar hold 4.5 to 1, and no title can reach the light end of the blue, because the three buttons sit there on faces of their own', () => {
  const px = (v) => parseFloat(v) * (/rem$/.test(v) ? 16 : 1);
  const [name, icon, bar, button] = ['.window-name', '.window-bar::before', '.window-bar', '.window-bar i'].map((sel) => declared(sel));
  assert.deepEqual([name.margin, name['min-width'], name.overflow, name['text-overflow'], name['text-align']], ['0 auto 0 0', '0', 'hidden', 'ellipsis', undefined], 'a title starts at the left and is cut before the buttons');
  assert.equal(button.background, 'var(--icy)');
  const titles = ['index.html', 'privacy.html', 'terms.html', 'confirm.html'].flatMap((f) => [...readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').matchAll(/<span class="window-name"[^>]*>([^<]+)</g)].map((m) => m[1].replace('&#39;', "'")));
  assert.ok(titles.length >= 20, `${titles.length} titles`);
  const wide = (t) => [...`${t}${/\.jpg$/.test(t) ? '' : ' - notepad'}`].reduce((sum, c) => sum + (/[mw]/.test(c) ? 0.9 : 0.62), 0) * px(name['font-size']);
  const start = px(bar.padding.split(' ')[1]) + px(icon.width) + px(icon['margin-right']);
  const buttons = 3 * px(button.width) + px(declared('.window-bar i:nth-of-type(3)')['margin-left']) + px(bar.padding.split(' ')[1]);
  for (const t of titles) assert.ok((start + wide(t)) / (start + wide(t) + buttons) <= REACH / 100, `"${t}" can end past ${REACH}% of a narrow bar, where the blue is too light for it`);
  const [left, right] = stops(bar.background);
  for (const vars of ['light', 'dark'].map(palette)) {
    for (const s of [left, `color-mix(in srgb,${right} ${REACH}%,${left})`]) assert.ok(ratio(resolve(name.color, vars), resolve(s, vars)) >= 4.5, `title bar words on ${s}`);
    assert.ok(ratio(resolve('var(--words)', vars), resolve(declared('.window').background, vars)) >= 4.5, 'window ink text on the gray');
  }
  assert.deepEqual([flat(declared('.taskbar', offDesk).color), flat(declared('.taskbar', offDesk).background)], ['#000000', '#FFFFFF'], 'black on white is 21 to 1');
});

test('no gradient hides outside the rules: not in a style attribute, a style element, a data picture in the css or the page, nor in the script', () => {
  assert.deepEqual(looseGradients(), []);
});

test('the gradient scanner really finds the hiding places', () => {
  const svg = (g) => `url("data:image/svg+xml,${encodeURIComponent(`<svg><defs><${g}Gradient id='a'/></defs></svg>`)}")`;
  assert.equal(looseGradients('<p style="background:linear-gradient(red,blue)">', '', '').length, 1);
  assert.equal(looseGradients('<p style="color:red;background-image:radial-gradient(red,blue)">', '', '').length, 1);
  assert.equal(looseGradients('<style>.a{background:linear-gradient(red,blue)}</style>', '', '').length, 1);
  assert.equal(looseGradients('', `.a{background-image:${svg('linear')}}`, '').length, 1);
  assert.equal(looseGradients('', `.a{background-image:${svg('radial')}}`, '').length, 1);
  assert.equal(looseGradients(`<div style="background:${svg('radial')}">`, '', '').length >= 1, true);
  assert.equal(looseGradients('', '', "el.style.background = 'linear-gradient(red,blue)'").length >= 1, true);
  assert.equal(looseGradients('<p><svg><defs><linearGradient id="x"/></defs></svg></p>', '', '').length, 1, 'a drawn gradient in the page, outside Belfy');
  assert.equal(looseGradients('<p><svg><radialGradient id="x"/></svg></p><span class="logo-body"><svg><radialGradient id="y"/></svg></span>', '', '').length, 1, 'Belfy keeps hers, nobody else does');
  assert.deepEqual(looseGradients('<span class="logo-body"><svg><linearGradient id="y"/></svg></span>', '', ''), [], 'her own drawing is the one place');
  assert.deepEqual(looseGradients('<p style="color:red"><svg><rect/></svg>', '.a{color:red}', 'let a = 1'), []);
});
