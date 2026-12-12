import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const css = readFileSync(new URL('../style.css', import.meta.url), 'utf8');
const motion = css.match(/@media \(prefers-reduced-motion:no-preference\)\{([\s\S]*?)\n\}/)?.[1] ?? '';

test('hero pieces fade up 8px without touching transform, so dragging still works', () => {
  assert.match(css, /@keyframes enter\{from\{opacity:0;translate:0 8px\}\}/, 'one fade-up keyframe like heyclicky');
  assert.doesNotMatch(css.match(/@keyframes enter\{[^}]*\}\}/)?.[0] ?? '', /transform/, 'the toys drag with transform, so the intro uses translate instead');
});

test('the hero words are there on the very first frame: nothing in the hero copy fades or rises, and only the decoration beside it eases in', () => {
  assert.doesNotMatch(css, /\.hero-copy[^{}]*\{[^}]*animation/, 'no entrance on the headline, the line, the form or the privacy line');
  assert.doesNotMatch(css, /--i:/, 'no stagger steps are left');
  assert.match(motion, /\.stage\{animation:enter \.45s ease-out \.25s backwards\}/, 'Belfy still rises in beside the words');
});

test('with reduced motion nothing fades in', () => {
  const outside = css.replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}/, '');
  assert.doesNotMatch(outside, /animation(-name)?:[^;}]*\benter\b/, 'the intro lives only inside the no-preference block');
});
