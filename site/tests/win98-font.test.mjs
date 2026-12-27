import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { declared, declaredAt, rulesIn } from './css.mjs';
import { palette, resolve, ratio } from './colour.mjs';

const at = (p) => new URL(`../${p}`, import.meta.url);
const PAGES = ['index.html', 'privacy.html', 'terms.html', 'confirm.html'];
const SCREENS = [20, 24.4, 48, 80, 90];

test('John 2026-12-27, "copy exactly that for the whole site": every typed word uses the dotted Windows letters first', () => {
  assert.equal(declared(':root')['--sans'], 'W95FA,"W95FA stand-in","MS Sans Serif","Microsoft Sans Serif",Arial,Helvetica,sans-serif');
  assert.equal(declared('body')['font-family'], 'var(--sans)');
  for (const r of rulesIn().filter((rule) => !rule.sels.includes('@font-face'))) {
    const font = `${r.decls['font-family'] ?? ''}${r.decls.font ?? ''}`;
    if (font) assert.match(font, /var\(--sans\)|^inherit$/, r.sels.join());
  }
  for (const sel of ['button', 'code']) assert.equal(declared(sel)['font-family'], 'inherit', `${sel} would pick its own font`);
  assert.equal(declared('input').font, 'inherit');
});

test('all four pages use the one style sheet and none sets a font of its own', () => {
  for (const page of PAGES) {
    const text = readFileSync(at(page), 'utf8');
    assert.match(text, /<link rel="stylesheet" href="style\.css">/, page);
    assert.doesNotMatch(text, /<style|font-family|style="[^"]*font|<font/, page);
  }
  for (const script of readdirSync(at('.')).filter((f) => f.endsWith('.js'))) assert.doesNotMatch(readFileSync(at(script), 'utf8'), /font-family|fontFamily|\.font\s*=/, script);
});

test('no copy of the Microsoft font is put on the site, only the free W95FA', () => {
  assert.deepEqual(readdirSync(at('.'), { recursive: true }).filter((f) => /\.(ttf|otf|woff2?|eot)$/i.test(f) || /micross/i.test(f)).map((f) => f.replaceAll('\\', '/')), ['fonts/w95fa.woff']);
  assert.doesNotMatch(readFileSync(at('fonts/w95fa.woff'), 'latin1'), /Microsoft/);
});

test('the font only has normal, and the browser thickens it once for bold, so those are the only two weights', () => {
  for (const r of rulesIn()) {
    const weight = r.decls['font-weight'] ?? r.decls.font?.match(/^(\d{3}|bold|normal)\s/)?.[1];
    if (weight) assert.match(weight, /^(400|700)$/, `${r.sels.join()} is ${weight}`);
  }
  for (const sel of ['h1', 'h2']) assert.equal(declared(sel)['font-weight'], '700', sel);
});

const TWICE = ['.window-name', '.start', 'b', 'strong', '.chat dt', '.note-tab', '.cue', '.form-note', '.gallery h3'];
test('small bold words are bold the way Windows 98 made bold: each letter drawn twice, 1px apart, with 1px more room, never the blurry browser bold', () => {
  for (const sel of TWICE) {
    const d = declared(sel);
    assert.deepEqual([d['font-weight'] ?? d.font.slice(0, 3), d['text-shadow'], d['letter-spacing']], ['400', '1px 0', '1px'], sel);
  }
  assert.deepEqual([declared('.chat time')['text-shadow'], declared('.chat time')['letter-spacing']], ['none', '0'], 'the date sits inside the bold name but stays plain');
});

test('every other word keeps the room the font gives it, never squeezed or spread, but for the Windows98 strip in the Start menu, tight like the picture John sent', () => {
  for (const r of rulesIn()) if (!r.sels.every((sel) => TWICE.includes(sel))) assert.match(r.decls['letter-spacing'] ?? '0', r.sels.join() === '.start-menu>span' ? /^-\.03em$/ : /^0$/, r.sels.join());
});

test('body words and the letters are 16px on every screen', () => {
  for (const rem of SCREENS) {
    assert.equal(declaredAt('body', rem)['font-size'], '1rem', `body at ${rem}rem`);
    assert.equal(declaredAt('.letter', rem)['font-size'], '1rem', `letter at ${rem}rem`);
  }
});

test('links, labels and soft words read at 4.5 to 1 on the grey, in light and dark', () => {
  const low = [];
  for (const mode of ['light', 'dark']) for (const name of ['link', 'label', 'soft']) for (const face of ['icy', 'page']) {
    const vars = palette(mode);
    const got = ratio(resolve(`var(--${name})`, vars), resolve(`var(--${face})`, vars));
    if (got < 4.5) low.push(`${mode} --${name} on --${face} ${got.toFixed(2)}`);
  }
  assert.deepEqual(low, []);
});
