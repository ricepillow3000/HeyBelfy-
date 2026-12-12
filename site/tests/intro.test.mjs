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

test('the hero words rise one by one 16ms apart, then the demo window follows, all done under a second', () => {
  assert.match(motion, /\.hero-copy>\*\{animation:enter \.45s ease-out calc\(var\(--i,0\) \* 16ms\) backwards\}/, 'each hero piece fades up 0.45s with a stagger');
  assert.match(motion, /\.stage\{animation:enter \.45s ease-out \.25s backwards\}/, 'Belfy rises right behind the first words');
  const copy = html.match(/<div class="hero-copy">([\s\S]*?)<\/div>\s*<div class="stage">/)[1];
  const kids = (copy.match(/\n      <(p|h1|form)\b/g) || []).length;
  const steps = [...motion.matchAll(/\.hero-copy>:nth-child\((\d+)\)\{--i:(\d+)\}/g)].map((m) => [+m[1], +m[2]]);
  assert.equal(steps.length, kids - 1, `every hero piece after the first gets its own step (${kids} pieces)`);
  assert.ok(steps.every(([n, i]) => i === n - 1), 'steps count up in page order');
  assert.ok((kids - 1) * 50 + 450 < 1000, 'the whole intro is done in under a second');
});

test('with reduced motion nothing fades in', () => {
  const outside = css.replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}/, '');
  assert.doesNotMatch(outside, /animation(-name)?:[^;}]*\benter\b/, 'the intro lives only inside the no-preference block');
});

test('nothing later switches the intro off for hero pieces', () => {
  const tail = css.slice(css.indexOf('.hero-copy>:nth-child(5)'));
  assert.doesNotMatch(tail, /(\.hero-copy|\.demo \.win-logo)[^{}]*\{[^}]*animation(-name)?:none/, 'a later animation:none hides the intro for those pieces, remove it');
});
