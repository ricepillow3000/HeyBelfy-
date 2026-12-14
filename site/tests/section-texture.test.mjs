import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css } from './source.mjs';
import { declared } from './css.mjs';

const dataUris = [...css.matchAll(/url\("data:image\/svg\+xml,([^"]*)"\)/g)].map((m) => decodeURIComponent(m[1])).filter((u) => /viewBox='0 0 28 28'/.test(u));

test('the ice sections are calm: no pale pixel blobs beside the heading or the note, no texture picture at all, only the cards and the window on a flat icy colour', () => {
  assert.equal(dataUris.length, 0, 'no glow picture');
  assert.doesNotMatch(css, /\.(meet|note)::after/, 'the smudges are gone');
  assert.equal(declared('.meet').isolation, 'isolate');
  assert.doesNotMatch(css, /repeat-y/, 'no strips repeating down the margins');
});

test('the gaps between sections are closed: the cards run to the note with one small step, and the note window is as wide as the cards', () => {
  assert.equal(declared('.meet')['padding-block'], 'calc(var(--section) / 2)');
  assert.equal(declared('.note')['padding-top'], 'calc(var(--section) / 2)', 'the same half gap as every section');
  const founder = declared('.win-founder');
  assert.equal(founder['max-width'], '45rem', 'the window is a 720px column');
  assert.equal(founder.margin, '0 auto');
});

