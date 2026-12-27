import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css, motion, outsideMedia } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';
import { palette, ratio, resolve } from './colour.mjs';

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const small = { 'confirm.html': ['yes, that&#39;s me', 'back home'], 'privacy.html': ['back home'], 'terms.html': ['back home'] };

test('John 2026-12-27: every button on the small pages is a gray Win98 bevel with only words in it: a yes on confirm and a back home everywhere', () => {
  for (const [page, words] of Object.entries(small)) {
    const main = read(page).match(/<main[\s\S]*<\/main>/)[0];
    const buttons = [...main.matchAll(/<(a|button)\b([^>]*)>([\s\S]*?)<\/\1>/g)].filter((m) => m[1] === 'button' || /class="/.test(m[2]));
    assert.deepEqual(buttons.map((m) => m[3]), words, page);
    for (const [whole, tag, attrs] of buttons) assert.equal(attrs.match(/class="([^"]*)"/)[1], `bevel button ${tag === 'button' ? 'button-main' : 'button-soft'}`, whole);
  }
});

test('John 2026-12-27: no shiny round button is left anywhere, not on a page, in the styles or in a script', () => {
  for (const f of ['index.html', ...Object.keys(small), 'style.css', 'app.js', 'confirm.js', 'pin.js']) assert.doesNotMatch(read(f), /glossy|pill-shine|radius:\s*9+px/, f);
});

test('a button on a small page is only as wide as its words and 44px tall, waits hidden until the script shows it, and shows a waiting mouse while it sends', () => {
  const bevel = declared('.bevel', outsideMedia);
  assert.equal(bevel.display, 'inline-flex', 'inline so a lone button is as wide as its words, never stretched');
  assert.equal(bevel['min-height'], '2.75rem');
  for (const sel of ['.window-body', '.legal .window-body']) assert.doesNotMatch(declared(sel).display ?? 'block', /flex|grid/, `${sel} would stretch it`);
  for (const k of ['width', 'min-width', 'flex']) for (const sel of ['.bevel', '.button', '.legal .button', '.legal .window-body>.button']) assert.equal(declared(sel)[k], undefined, `${sel} ${k}`);
  assert.equal(declared('.legal .button[hidden]').display, 'none');
  assert.equal(declared('.legal .button:disabled').cursor, 'wait');
});

test('the words on a bevel hold 4.5 to 1 on its gray, light and dark', () => {
  const { color, background } = declared('.bevel');
  for (const mode of ['light', 'dark']) assert.ok(ratio(resolve(color, palette(mode)), resolve(background, palette(mode))) >= 4.5, mode);
});

test('a drawn button presses to .97 in .12s and tips a little under a mouse, only when motion is allowed and never while it is busy', () => {
  assert.equal(declared('.drawn:active', motion).scale, '.97');
  assert.equal(declared('.drawn', motion).transition, 'rotate .2s var(--spring),scale .12s');
  assert.match(motion, /@media \(hover:hover\)\{\.drawn:not\(:disabled\):hover\{rotate:-1\.5deg\}\}/);
  assert.doesNotMatch(css.replace(motion, ''), /\.drawn(?::active|:not\(:disabled\):hover)/, 'no press motion for reduced motion');
  assert.equal(declared('.drawn:disabled').cursor, 'wait');
});

test('the drawn buttons are never stretched: no grow in the join row at any width, the picture keeps its shape, and the row styles no button that is not there', () => {
  for (const rem of [20, 23.4, 48, 90]) {
    assert.equal(declaredAt('.drawn', rem).flex, '0 0 auto', `${rem}rem`);
    assert.equal(declaredAt('.join-row .drawn', rem).flex, undefined, `${rem}rem`);
    assert.deepEqual([declaredAt('.drawn img', rem).width, declaredAt('.drawn img', rem).height], ['100%', 'auto']);
  }
  const stretch = rulesIn(css).flatMap((r) => r.sels.filter((s) => /\.(?:drawn|join)[\w-]*(?::[\w-]+(?:\([^)]*\))?)*$/.test(s) && !s.endsWith('.join-row')).flatMap((s) => Object.entries(r.decls).filter(([k]) => /^flex(?:-grow|-basis|-shrink)?$|^(?:align|justify)-self$/.test(k)).map(([k, v]) => `${s} ${k}:${v}`)));
  assert.deepEqual(stretch, ['.drawn flex:0 0 auto'], 'one flex rule for the drawn buttons, so the short and tall laptop blocks cannot stretch them either');
  const inRow = [...new Set([...css.matchAll(/\.join-row \.([\w-]+)/g)].map((m) => m[1]))];
  const row = html.match(/<div class="join-row">[\s\S]*?<\/div>/)[0];
  assert.deepEqual(inRow.filter((c) => !new RegExp(`class="(?:[^"]* )?${c}[ "]`).test(row)), [], 'dead rules in the join row');
});

test('the ink in every drawn button holds 4.5 to 1 on the colour inside its lines, and the handwriting on the see the alarm link holds it on the desk and on the page, light and dark', () => {
  const art = [...new Set([...html.matchAll(/class="drawn[^"]*"[^>]*><img src="(img\/[\w-]+\.svg)"/g)].map((m) => m[1]))];
  assert.equal(art.length, 9);
  for (const file of art) {
    const fills = [...new Set([...read(file).matchAll(/fill="(#[0-9A-F]{6})"/g)].map((m) => m[1]))];
    assert.equal(fills.length, 2, `${file} is one ink on one colour`);
    assert.ok(ratio(...fills.map((f) => resolve(f))) >= 4.5, `${file}: ${fills.join(' on ')}`);
  }
  for (const mode of ['light', 'dark']) for (const [ink, behind] of [['--lit', '--desk'], ['--words', '--page']]) assert.ok(ratio(resolve(`var(${ink})`, palette(mode)), resolve(`var(${behind})`, palette(mode))) >= 4.5, `${mode}: ${ink} on ${behind}`);
});
