import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { deadHelpers } from './dead.mjs';

const dir = new URL('./', import.meta.url);
const files = Object.fromEntries(readdirSync(dir).filter((f) => f.endsWith('.mjs')).map((f) => [f, readFileSync(new URL(f, dir), 'utf8')]));
const dead = (name) => `a.test.mjs: delete ${name}, nothing uses it`;

test('a name that only shows up in a string or a comment is dead', () => {
  assert.deepEqual(deadHelpers({ 'a.test.mjs': "const tile = 1;\nconst s = '.tile-copy';\nuse(s);" }), [dead('tile')]);
  assert.deepEqual(deadHelpers({ 'a.test.mjs': 'const tile = 1;\n// tile\n/* tile */' }), [dead('tile')]);
});

test('a name that only shows up as a property is dead', () => {
  assert.deepEqual(deadHelpers({ 'a.test.mjs': 'const tile = 1;\nuse(o.tile);' }), [dead('tile')]);
});

test('async functions and destructured consts are checked', () => {
  assert.deepEqual(deadHelpers({ 'a.test.mjs': 'async function load() {}' }), [dead('load')]);
  assert.deepEqual(deadHelpers({ 'a.test.mjs': 'const { a, b: c } = o;\nuse(a);' }), [dead('c')]);
});

test('uses inside a template and a spread are real uses', () => {
  assert.deepEqual(deadHelpers({ 'a.test.mjs': 'const f = 1;\nconst g = [];\nuse(`${f}`, ...g);' }), []);
});

test('every import form counts as a use of an export', () => {
  const out = 'export const css = 1;';
  for (const user of ["import { css } from './x.mjs';\nuse(css);", "const { css } = await import('./x.mjs');\nuse(css);", "const c = (await import('./x.mjs')).css;\nuse(c);", "import * as s from './x.mjs';\nuse(s.css);", "const s = await import('./x.mjs');\nuse(s.css);"]) {
    assert.deepEqual(deadHelpers({ 'x.mjs': out, 'y.test.mjs': user }), [], user);
  }
});

test('an export nobody imports must lose its export', () => {
  assert.deepEqual(deadHelpers({ 'x.mjs': 'export const css = 1;\nuse(css);' }), ['x.mjs: drop the export on css, no test file imports it']);
});

test('an import nobody uses in the importing file is dead', () => {
  const out = { 'x.mjs': 'export const css = 1;' };
  assert.deepEqual(deadHelpers({ ...out, 'y.test.mjs': "import { css } from './x.mjs';\n" }), ['y.test.mjs: delete css, nothing uses it']);
  assert.deepEqual(deadHelpers({ ...out, 'y.test.mjs': "import d, { css } from './x.mjs';\nuse(css, d);" }), []);
});

test('an import written inside a string does not keep an export alive', () => {
  assert.deepEqual(deadHelpers({ 'x.mjs': 'export const css = 1;', 'y.test.mjs': 'const s = "import { css } from \'./x.mjs\'";\nuse(s);' }), ['x.mjs: delete css, nothing uses it']);
});

test('a regex after return or an arrow does not count as a use', () => {
  assert.deepEqual(deadHelpers({ 'a.test.mjs': 'const tile = 1;\nconst f = (s) => /tile/.test(s);\nuse(f);' }), [dead('tile')]);
  assert.deepEqual(deadHelpers({ 'a.test.mjs': 'const tile = 1;\nconst f = (s) => { return /tile/.test(s); };\nuse(f);' }), [dead('tile')]);
});

test('braces inside a template expression do not hide a use', () => {
  assert.deepEqual(deadHelpers({ 'a.test.mjs': 'const f = 1;\nuse(`${[f].map((x) => { return x; })}`);' }), []);
});

test('every name declared on one line is checked', () => {
  assert.deepEqual(deadHelpers({ 'a.test.mjs': 'const a = 1, b = 2;\nuse(a);' }), [dead('b')]);
  assert.deepEqual(deadHelpers({ 'a.test.mjs': 'const a = 1,\n  b = 2;\nuse(a);' }), [dead('b')]);
});

test('every helper in the tests is used, and every export is imported', () => {
  assert.deepEqual(deadHelpers(files), []);
});
