import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css } from './source.mjs';
import { declared, gradientRules, gradients, strays, GLASS, SCAN, PILL, looseGradients } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const NAMES = new Set(['sea', 'peri', 'edge', 'deep', 'indigo', 'icy', 'ink', 'pink', 'white', 'pale']);
const stops = (value) => [...value.matchAll(/color-mix\(in srgb,var\(--\w+\) \d+%,var\(--\w+\)\)|var\(--\w+\)/g)].map((m) => m[0]);

test('soft gradients are allowed only on windows, title bars, the taskbar and the start button, and banned on every other rule', () => {
  assert.deepEqual(GLASS, ['.window', '.window-bar', '.taskbar', '.start']);
  assert.deepEqual(strays(), [], 'a gradient anywhere else is a stray');
  const where = new Set(gradientRules().flatMap((g) => g.sels));
  assert.deepEqual([...where].sort(), ['.crt', '.glossy', '.glossy.button-main', '.pill-shine', '.start', '.taskbar', '.window', '.window-bar'], 'the four shiny places, the two scanline layers of the glass and the three pills');
  assert.deepEqual(PILL, ['.glossy', '.pill-shine', '.glossy.button-main']);
  assert.deepEqual(SCAN, ['.crt'], 'the glass layer carries only the fine scanlines and the soft shine');
  for (const sel of ['.glossy.song', '.glossy.button-soft', '.bevel', '.tile', 'body', '.hero', '.join', '.meet', '.note', '.foot', 'input', '.noise', '.bubble']) {
    assert.equal(/gradient\(/.test(declared(sel).background ?? ''), false, `${sel} stays flat`);
    assert.equal(/gradient\(/.test(declared(sel)['background-image'] ?? ''), false, `${sel} stays flat`);
  }
  assert.equal(gradients(css).length, gradientRules().length + 2, 'no gradient hides in a keyframe, a media query or a pseudo element; the glass rule holds three layers, the shine, the sheen and the scanlines');
});

test('every gradient is linear or radial, two or three stops, in logo palette colours only, and so gentle that neighbours stay under 2.5 to 1', () => {
  for (const g of gradientRules().filter((r) => !r.sels.some((s) => SCAN.includes(s) || PILL.includes(s)))) {
    assert.match(g.value, /^(linear|radial)-gradient\(/, `${g.sels}`);
    assert.equal(g.prop, 'background');
    const list = stops(g.value);
    assert.ok(list.length >= 2 && list.length <= 3, `${g.sels} has ${list.length} stops`);
    for (const s of list) {
      const names = [...s.matchAll(/var\(--(\w+)\)/g)].map((m) => m[1]);
      assert.ok(names.length && names.every((n) => NAMES.has(n)), `${g.sels}: ${s} is a palette colour`);
    }
    assert.doesNotMatch(g.value, /(\brgb\(|rgba|hsl|#|transparent|conic|repeating)/, `${g.sels}: no outside colours`);
    for (let i = 1; i < list.length; i++) assert.ok(ratio(resolve(list[i - 1]), resolve(list[i])) < 2.5, `${g.sels}: stops ${i - 1} and ${i} are gentle`);
  }
  assert.doesNotMatch(css, /(conic|repeating-radial)-gradient/);
  assert.equal((css.match(/repeating-linear-gradient/g) ?? []).length, 1, 'repeating lines only in the one scanline layer');
});

test('the glossy shine is there on the three places: title bars, the taskbar and the start button show a glassy lighter top half over a deeper base, windows tilt from white to ice', () => {
  assert.equal(declared('.window-bar').background, 'linear-gradient(var(--edge) 50%,var(--deep) 50%)');
  assert.equal(declared('.taskbar').background, 'linear-gradient(var(--edge) 50%,var(--indigo) 50%)');
  assert.equal(declared('.window').background, 'linear-gradient(var(--white),var(--icy))');
  assert.equal(declared('.start').background, 'linear-gradient(var(--white) 50%,var(--peri) 50%)');
  for (const sel of ['.window-bar', '.taskbar', '.start']) {
    const [top, bottom] = stops(declared(sel).background);
    assert.ok(ratio(resolve(top), resolve(bottom)) >= 2.2, `${sel}: the lighter top band is clearly visible against the base, ${ratio(resolve(top), resolve(bottom)).toFixed(2)} to 1`);
  }
  assert.equal(declared('.window-bar')['box-shadow'], 'inset 0 1px var(--peri)', 'a thin bright line over the top, like glass');
});

test('text on the glossy places still holds 4.5 to 1 at both ends of the gradient', () => {
  for (const sel of ['.window-bar', '.taskbar']) {
    for (const s of stops(declared(sel).background)) assert.ok(ratio(resolve('var(--white)'), resolve(s)) >= 4.5, `${sel} white text on ${s}`);
  }
  for (const s of stops(declared('.start').background)) assert.ok(ratio(resolve('var(--ink)'), resolve(s)) >= 4.5, `start ink text on ${s}`);
  for (const s of stops(declared('.window').background)) assert.ok(ratio(resolve('var(--ink)'), resolve(s)) >= 4.5, `window ink text on ${s}`);
});

test('the pill gloss has heyclicky\'s five stops at 0, 18, 50, 80 and 100 percent, only palette colours and white mixes, and nothing else gets that gradient', () => {
  const at = (v) => [...v.matchAll(/ (\d+)%(?:,|\)$)/g)].map((m) => Number(m[1]));
  for (const sel of ['.glossy', '.glossy.button-main']) {
    const g = declared(sel).background;
    assert.deepEqual(at(g.replace(/color-mix\((?:[^()]|\([^()]*\))*\)/g, 'MIX')), [0, 18, 50, 80, 100], `${sel}: stop positions`);
    assert.doesNotMatch(g, /#|\brgb|hsl|transparent/, `${sel}: palette variables and mixes only`);
    for (const n of g.match(/var\(--(\w+)\)/g)) assert.ok(NAMES.has(n.slice(6, -1)), `${sel}: ${n} is a palette colour`);
  }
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
