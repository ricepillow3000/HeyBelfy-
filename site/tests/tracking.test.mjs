import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css } from './source.mjs';
import { rulesIn, declared, declaredAt, noPills } from './css.mjs';

const HEADINGS = ['h1', 'h2', '.hero-copy h1', '.join h2'];
const family = (sel) => declared(sel)['font-family'] ?? declared(sel).font ?? '';

test('negative letter spacing is only for the big Figtree headings, h1 and h2, and is banned on every other rule', () => {
  const tight = rulesIn().flatMap((r) => (parseFloat(r.decls['letter-spacing'] ?? '0') < 0 ? r.sels.map((s) => [s, r.decls['letter-spacing']]) : []));
  assert.ok(tight.length >= 2, 'the big headings really are tightened');
  for (const [sel, value] of tight) assert.ok(HEADINGS.includes(sel) || (sel === '.glossy' && value === '-.54px'), `${sel} has ${value}: only h1 and h2 may be tight, and the pills at -.54px (John 2026-12-12: buttons are an exact heyclicky copy)`);
  assert.match(css, /letter-spacing:-\.035em/);
});

test('tight tracking never sets pixel or mono text, so only Figtree is tightened', () => {
  for (const sel of HEADINGS) {
    assert.doesNotMatch(family(sel), /var\(--(pixel|mono)\)/, `${sel} stays Figtree`);
    assert.doesNotMatch(family(`${sel} em`), /var\(--(pixel|mono)\)/);
  }
  for (const sel of ['.window-name', '.clock', '.status', '.eyebrow', '.nokia-note', '.tile-note']) assert.ok(parseFloat(declared(sel)['letter-spacing'] ?? '0') >= 0, `${sel} is never tight`);
});

test('tracking is written in em or 0, never in px (John 2026-12-12: buttons are an exact heyclicky copy, so pill rules alone are exempt), and h3 and the lede read at normal spacing on every screen', () => {
  for (const r of rulesIn(noPills())) {
    const track = r.decls['letter-spacing'];
    if (track) assert.match(track, /^(-?[\d.]+em|0)$/, `${r.sels.join()} tracks in em`);
  }
  for (const rem of [23.4, 48, 90]) for (const sel of ['h3', '.lede', 'body']) assert.equal(declaredAt(sel, rem)['letter-spacing'], undefined, `${sel} at ${rem}rem`);
});
