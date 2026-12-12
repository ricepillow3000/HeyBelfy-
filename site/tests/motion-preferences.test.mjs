import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, blocks } from './source.mjs';

test('smooth scrolling is only for people who allow motion: reduced motion switches it off', () => {
  assert.match(css, /(^|\n)html\{[^}]*scroll-behavior:smooth/, 'smooth by default');
  const reduce = blocks(css, '@media (prefers-reduced-motion:reduce)').join('\n');
  assert.match(reduce, /html\{scroll-behavior:auto\}/, 'the reduce block puts it back to auto');
});

