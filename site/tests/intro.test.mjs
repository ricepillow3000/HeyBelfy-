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

test('Belfy first, then the title, then each piece 16ms apart, all done under a second', () => {
  assert.match(motion, /\.desk>\*\{animation:enter \.45s ease-out calc\(110ms \+ var\(--i,0\) \* 16ms\) backwards\}/, 'each desk piece fades up 0.45s with a stagger');
  assert.match(motion, /\.desk>\.win-logo\{animation-delay:0s\}/, 'Belfy shows up first');
  assert.match(motion, /\.desk>\.hero-copy\{animation-delay:50ms\}/, 'then the title and buttons together');
  const desk = html.slice(html.indexOf('<div class="desk">'), html.indexOf('<section id="readme"'));
  let depth = 0, kids = 0;
  for (const m of desk.matchAll(/<(\/?)(div|span|svg|figure)\b[^>]*?(\/?)>/g)) {
    if (m[1]) { depth--; continue; }
    if (depth === 1) kids++;
    if (!m[3]) depth++;
  }
  const steps = [...motion.matchAll(/\.desk>:nth-child\((\d+)\)\{--i:(\d+)\}/g)].map((m) => [+m[1], +m[2]]);
  assert.equal(steps.length, kids - 1, `every desk piece after the first gets its own step (${kids} pieces)`);
  assert.ok(steps.every(([n, i]) => i === n - 1), 'steps count up in page order');
  assert.ok(110 + (kids - 1) * 16 + 450 < 1000, 'the whole intro is done in under a second');
});

test('with reduced motion nothing fades in', () => {
  const outside = css.replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}/, '');
  assert.doesNotMatch(outside, /animation(-name)?:[^;}]*\benter\b/, 'the intro lives only inside the no-preference block');
});

test('nothing later switches the intro off for desk pieces', () => {
  const tail = css.slice(css.indexOf('.desk>.hero-copy{animation-delay:50ms}'));
  assert.doesNotMatch(tail, /(\.desk>|\.toy|\.deco|\.icons|\.sticker)[^{}]*\{[^}]*animation(-name)?:none/, 'a later animation:none hides the intro for those pieces, remove it');
});
