import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { css } from './source.mjs';

const at = (p) => new URL(`../${p}`, import.meta.url);
const text = readFileSync(at('_headers'), 'utf8').replace(/\r\n/g, '\n');
const rules = Object.fromEntries(text.split(/\n(?=\S)/).map((b) => {
  const [path, ...lines] = b.split('\n').filter(Boolean);
  return [path, Object.fromEntries(lines.map((l) => { const [k, ...v] = l.trim().split(': '); return [k.toLowerCase(), v.join(': ')]; }))];
}));

test('fonts and the Rive runtime never change under their name, so a return visit skips the network for them', () => {
  for (const path of ['/fonts/*', '/vendor/*']) assert.equal(rules[path]?.['cache-control'], 'public, max-age=31536000, immutable', path);
});

test('pictures are kept for a week', () => {
  for (const path of ['/gif/*', '/img/*']) assert.equal(rules[path]?.['cache-control'], 'public, max-age=604800', path);
});

test('the page, its script, its styles and the Rive files keep revalidating, and the catch-all rule never sets a cache header that would stack on the others', () => {
  assert.deepEqual(Object.keys(rules).sort(), ['/*', '/fonts/*', '/gif/*', '/img/*', '/vendor/*']);
  assert.equal(rules['/*']['cache-control'], undefined);
  assert.ok(rules['/*']['content-security-policy'], 'the safety headers still cover every path');
});

test('Geist Mono and Pixelify Sans are small woff2 subsets, the big ttf files are gone', () => {
  for (const [name, family] of [['GeistMono', 'Geist Mono'], ['PixelifySans', 'Pixelify Sans']]) {
    const file = at(`fonts/${name}.woff2`);
    assert.equal(readFileSync(file).subarray(0, 4).toString('latin1'), 'wOF2', `${name} is a real woff2`);
    assert.ok(statSync(file).size < 30_000, `${name} is ${statSync(file).size} bytes`);
    assert.equal(existsSync(at(`fonts/${name}.ttf`)), false);
    assert.ok(css.includes(`font-family:${family.includes(' ') ? `"${family}"` : family};src:url(fonts/${name}.woff2) format("woff2")`), `${name} face`);
  }
});
