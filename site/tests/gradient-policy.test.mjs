import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, offDesk } from './source.mjs';
import { declared, gradientRules, gradients, strays, GLASS, SCAN, PILL, looseGradients } from './css.mjs';
import { palette, resolve, ratio, lum } from './colour.mjs';

const NAMES = new Set(['sea', 'peri', 'edge', 'deep', 'indigo', 'icy', 'ink', 'pink', 'white', 'pale', 'idle', 'page', 'glow', 'glow-to']);
const WASHES = ['.gloss::before,.gloss::after background', '.stage::before background', '.tile-ask .tile-body background', '.belfy-px::after background'];
const stops = (value) => [...value.matchAll(/color-mix\(in srgb,var\(--[\w-]+\) \d+%,var\(--[\w-]+\)\)|var\(--[\w-]+\)/g)].map((m) => m[0]);

test('John 2026-12-23: soft gradients are allowed only on windows, title bars and the pills, plus four that put Belfy in a real room: the light on her glass, her shadow on the carpet, the same shadow under each little Belfy and the wash over the room photo', () => {
  assert.deepEqual(GLASS, ['.window', '.window-bar', '.inactive>.window-bar', '.taskbar'], 'John 2026-12-22: a window you are not in fades its title bar, like Win98');
  assert.deepEqual(strays(), WASHES, 'a gradient anywhere else is a stray');
  const where = new Set(gradientRules().flatMap((g) => g.sels));
  assert.deepEqual([...where].sort(), ['.glossy', '.glossy.button-main', '.glossy.join-now', '.glossy.nav-join', '.pill-shine', '.window', '.window-bar', '.inactive>.window-bar', '.gloss::before', '.gloss::after', '.stage::before', '.tile-ask .tile-body', '.belfy-px::after'].sort(), 'the windows, the pill rules and the four washes');
  assert.deepEqual(PILL, ['.glossy', '.glossy.button-main', '.glossy.nav-join', '.glossy.join-now', '.pill-shine']);
  assert.deepEqual(SCAN, [], 'the tape effect is gone');
  for (const sel of ['.glossy.song', '.glossy.button-soft', '.bevel', '.tile', 'body', '.hero', '.taskbar', '.join', '.meet', '.note', '.foot', 'input', '.noise', '.bubble']) {
    assert.equal(/gradient\(/.test(declared(sel).background ?? ''), false, `${sel} stays flat`);
    assert.equal(/gradient\(/.test(declared(sel)['background-image'] ?? ''), false, `${sel} stays flat`);
  }
  assert.equal(gradients(css).length, gradientRules().length, 'no gradient hides in a keyframe, a media query or a pseudo element; every rule holds one gradient, the glass too');
});

test('every gradient is linear or radial, two or three stops, in logo palette colours only, and so gentle that neighbours stay under 2.5 to 1', () => {
  for (const g of gradientRules().filter((r) => !r.sels.some((s) => SCAN.includes(s) || PILL.includes(s)) && !WASHES.includes(`${r.sels.join()} ${r.prop}`))) {
    assert.match(g.value, /^(linear|radial)-gradient\(/, `${g.sels}`);
    assert.equal(g.prop, 'background');
    const list = stops(g.value);
    assert.ok(list.length >= 2 && list.length <= 3, `${g.sels} has ${list.length} stops`);
    for (const s of list) {
      const names = [...s.matchAll(/var\(--([\w-]+)\)/g)].map((m) => m[1]);
      assert.ok(names.length && names.every((n) => NAMES.has(n)), `${g.sels}: ${s} is a palette colour`);
    }
    assert.doesNotMatch(g.value, /(\brgb\(|rgba|hsl|#|transparent|conic|repeating)/, `${g.sels}: no outside colours`);
    for (let i = 1; i < list.length; i++) assert.ok(ratio(resolve(list[i - 1]), resolve(list[i])) < 2.5, `${g.sels}: stops ${i - 1} and ${i} are gentle`);
  }
  assert.doesNotMatch(css, /(conic|repeating-radial)-gradient/);
  assert.doesNotMatch(css, /repeating-linear-gradient/, 'no straight-repeat scanlines');
});

test('John 2026-12-23: the four washes are each one colour that only fades, so they look like light and shade, and the ask stays easy to read over the photo', () => {
  const fades = (sel) => [...declared(sel).background.matchAll(/rgb\((\d+) (\d+) (\d+)\/([\d.]+)\)/g)].map(([, r, g, b, a]) => ({ colour: [+r, +g, +b], strength: +a }));
  const [white, deep] = [resolve('var(--white)'), resolve('var(--deep)')];
  assert.deepEqual(fades('.gloss::before').map((s) => s.colour), [white, white], 'the ceiling light is the cozy white');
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

test('John 2026-12-23: the shine is calmer for the cozy look: title bars fade from deep to dusk blue, windows tilt from white to ice, and the taskbar is one flat icy bar on phones too', () => {
  assert.equal(declared('.window-bar').background, 'linear-gradient(90deg,var(--glow),var(--glow-to))');
  assert.equal(declared('.taskbar', offDesk).background, 'var(--icy)');
  assert.equal(declared('.window').background, 'linear-gradient(var(--page),var(--icy))');
  assert.equal(declared('.window-bar')['box-shadow'], undefined, 'a Win98 bar has no glass line over the top');
});

test('John 2026-12-23: words on the new cozy bars and windows still hold 4.5 to 1, at both ends of a fade', () => {
  for (const vars of ['light', 'dark'].map(palette)) for (const s of stops(declared('.window-bar').background)) assert.ok(ratio(resolve(declared('.window-name').color, vars), resolve(s, vars)) >= 4.5, `title bar words on ${s}`);
  assert.ok(ratio(resolve(declared('.taskbar', offDesk).color), resolve(declared('.taskbar', offDesk).background)) >= 4.5, 'taskbar words');
  for (const s of stops(declared('.window').background)) assert.ok(ratio(resolve('var(--ink)'), resolve(s)) >= 4.5, `window ink text on ${s}`);
});

test('John 2026-12-12: buttons are an exact heyclicky copy, so the pill gradients are the measured heyclicky ones, not logo palette colours, white three stops and aqua five stops, and nothing else gets them', () => {
  assert.equal(declared('.glossy').background, 'linear-gradient(rgb(251,251,251) 0%,rgb(237,237,237) 42%,rgb(228,228,228) 100%)');
  assert.equal(declared('.glossy.button-main').background, 'linear-gradient(rgb(237,244,255) 0%,rgb(214,231,255) 18%,rgb(162,199,255) 50%,rgb(153,203,248) 80%,rgb(162,210,247) 100%)');
  for (const sel of ['.glossy.song', '.glossy.button-soft', '.bevel', '.tile']) assert.equal(/gradient/.test(JSON.stringify(declared(sel))), false, sel);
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
