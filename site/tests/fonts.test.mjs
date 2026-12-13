import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { html, css } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';

const at = (p) => new URL(`../${p}`, import.meta.url);
const faces = [...css.matchAll(/@font-face\{([^}]*)\}/g)].map((m) => m[1]);
const family = (f) => f.match(/font-family:("[^"]+"|[\w]+)/)[1].replace(/"/g, '');
const fontOf = (r) => (r.decls['font-family'] ?? '') + (r.decls.font ?? '');
const using = (name) => rulesIn().filter((r) => fontOf(r).includes(`var(--${name})`)).flatMap((r) => r.sels).sort();

test('four font files, each with its own face and licence: Figtree, Geist Mono, Inter and Pixelify Sans', () => {
  assert.deepEqual(faces.map((f) => `${family(f)}${/font-style:italic/.test(f) ? ' italic' : ''}`).sort(), ['Figtree', 'Geist Mono', 'Inter', 'Pixelify Sans']);
  for (const f of faces) {
    assert.match(f, /font-display:swap/);
    assert.match(f, /format\("(truetype|woff2)"\)/);
    assert.ok(existsSync(at(f.match(/url\(([^)]+)\)/)[1])), `${family(f)} file is in the repo`);
  }
  for (const name of ['figtree', 'pixelify', 'geistmono', 'inter']) assert.match(readFileSync(at(`licenses/OFL-${name}.txt`), 'utf8'), /SIL OPEN FONT LICENSE Version 1\.1/, name);
});

test('VT323 is gone: no file, no licence, no face, Geist Mono sets the clock and the Nokia', () => {
  assert.equal(existsSync(at('fonts/VT323-Regular.ttf')), false);
  assert.equal(existsSync(at('licenses/OFL-vt323.txt')), false);
  assert.doesNotMatch(css, /VT323|--lcd/);
  assert.doesNotMatch(html, /VT323/);
});

test('two roles beside the pixel face: sans for every word and button, mono for the small facts, and the pixel face only in title bars', () => {
  const root = declared(':root');
  assert.equal(root['--serif'], undefined, 'no serif at all');
  assert.match(root['--mono'], /^"Geist Mono",ui-monospace,/, 'a mono fallback while the file loads');
  assert.equal(using('pixel').join(), '.window-name', 'the pixel face sets only title bars, the signature is mono');
  assert.deepEqual(using('mono'), ['.clock', '.eyebrow', '.form-note[data-state=capsule]', '.meta', '.nokia-note', '.pixel-note', '.signature', '.status', '.tray-clock'].sort());
  const used = new Set(rulesIn().flatMap((r) => fontOf(r).match(/var\(--(\w+)\)/g) ?? []));
  assert.deepEqual([...used].sort(), ['var(--mono)', 'var(--pixel)', 'var(--sans)']);
});

test('micro labels, badges, the version tag, status lines and the clocks are mono and small', () => {
  for (const sel of ['.eyebrow', '.pixel-note', '.status', '.meta', '.tray-clock', '.nokia-note']) {
    const size = parseFloat(declaredAt(sel, 90)['font-size']) * 16;
    assert.ok(size >= 12 && size <= 18, `${sel} is ${size}px`);
  }
  assert.match(html, /<p class="eyebrow">meet belfy<\/p>/);
  assert.match(html, /<time class="tray-clock"/);
});

test('the licences list names each font and links its licence', () => {
  const credits = html.match(/<details class="licences[^"]*">[\s\S]*?<\/details>/)[0];
  for (const [name, file] of [['Figtree', 'figtree'], ['Pixelify Sans', 'pixelify'], ['Geist Mono', 'geistmono'], ['Inter', 'inter']]) {
    assert.match(credits, new RegExp(name), `${name} is credited`);
    assert.match(credits, new RegExp(`href="licenses/OFL-${file}\\.txt"`), `${name} links its licence`);
  }
  assert.doesNotMatch(credits, /VT323/);
});

test('the one font the first screen needs is preloaded, the rest load when used', () => {
  const preloads = [...html.matchAll(/<link rel="preload"[^>]*>/g)].map((m) => m[0]);
  assert.deepEqual(preloads.map((p) => p.match(/href="([^"]+)"/)[1]), ['fonts/Figtree.ttf']);
  for (const p of preloads) assert.match(p, /as="font" type="font\/ttf" crossorigin/);
});

test('the time capsule label is set in Geist Mono at a firm weight, so it never reads as a thin Courier: the page font face covers every weight and the label asks for 500', async () => {
  const { declared } = await import('./css.mjs');
  const label = declared('.nokia-note');
  assert.equal(label['font-family'], 'var(--mono)');
  assert.equal(label['font-weight'], '500');
});

test('Inter is one small weight 500 woff2 subset, never italic, and sets only the four heyclicky buttons', () => {
  const face = faces.find((f) => family(f) === 'Inter');
  assert.match(face, /src:url\(fonts\/Inter-500\.woff2\) format\("woff2"\);font-weight:500;font-display:swap/);
  assert.doesNotMatch(face, /italic/);
  const file = at('fonts/Inter-500.woff2');
  assert.ok(statSync(file).size < 40_000, 'under 40 KB, so the first paint and the join tap stay quick');
  assert.equal(readFileSync(file).subarray(0, 4).toString('latin1'), 'wOF2', 'a real woff2 file');
  assert.equal(existsSync(at('fonts/Inter.ttf')), false, 'the big variable file is gone');
  assert.equal(existsSync(at('fonts/Inter-Italic.ttf')), false);
  assert.match(html.match(/<details class="licences[^"]*">[\s\S]*?<\/details>/)[0], /Inter, a small subset/, 'the credits say it is a subset');
  assert.equal(declared('.glossy.button-soft')['font-family'], 'Inter,-apple-system,BlinkMacSystemFont,sans-serif');
});
