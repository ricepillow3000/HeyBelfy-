import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, js, css, outsideMedia, motion } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';

const rubber = new Function(`${js.match(/const rubber = [^\n]+/)?.[0] ?? 'const rubber = null;'}; return rubber;`)();

test('the pull is a rubber band: close to the finger for small tugs, never past the cap for big ones', () => {
  assert.equal(typeof rubber, 'function', 'app.js has a rubber helper');
  assert.equal(rubber(0, 40), 0);
  assert.ok(Math.abs(rubber(4, 40) - 4) < 0.1, 'a small tug follows the finger');
  assert.ok(rubber(200, 40) <= 40 && rubber(200, 40) > 39.9, 'a 200px drag stops at the cap');
  assert.ok(rubber(30, 40) < rubber(60, 40), 'pulling further always pulls a bit more');
  assert.ok(rubber(10000, 28) <= 28);
});

test('a press aims the squish and a drag pulls the bubble, all through css variables', () => {
  assert.match(js, /'--px'/);
  assert.match(js, /'--py'/);
  assert.match(js, /innerWidth < 600 \? 28 : 40/, 'a smaller cap on a phone');
  assert.match(js, /setPointerCapture/);
  assert.match(js, /if \(grip\.dragged\) \{\n\s*grip\.dragged = false;\n\s*return;\n\s*\}/, 'a real drag is not a click');
  const logo = declaredAt('.win-logo', 90);
  assert.match(logo['transform-origin'], /var\(--px/);
  assert.match(logo['transform-origin'], /var\(--py/);
  assert.equal(logo['touch-action'], 'none', 'only the bubble stops swipes, the rest of the page still scrolls');
  assert.match(css, /@keyframes poke\{[^@]*var\(--px/, 'the poke tilts and dents toward the spot');
});

test('the pull and the spring back only run with motion allowed, and a held press still shows something without it', () => {
  const live = declared('.win-logo', motion);
  assert.match(live.translate ?? '', /var\(--tx/);
  assert.match(live.transform ?? '', /var\(--ps/);
  assert.match(live.transition ?? '', /translate [.\d]+s var\(--spring\)/, 'springs back on release');
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.win-logo.pulling'))?.decls.transition, 'none', 'follows the finger exactly while held');
  assert.equal(rulesIn(outsideMedia).find((r) => r.sels.includes('.win-logo.pulling'))?.decls.scale, '.97', 'a held press dips a little for everyone');
  assert.equal(rulesIn(outsideMedia).find((r) => r.sels.includes('.win-logo'))?.decls.translate, undefined, 'no pull without motion');
});

test('John 2026-12-23: the bubble shows the real logo, the very same drawing; only the glass and the two soft shadows have new colours, so the room shows through', () => {
  const art = html.match(/<span class="logo-body">\s*(<svg[\s\S]*?<\/svg>)/)[1];
  const logo = readFileSync(new URL('../../brand/belfy-logo.svg', import.meta.url), 'utf8').replace(/\r\n/g, '\n').trim();
  const drawing = (svg) => svg.replace(/ stop-color="[^"]*"| stop-opacity="[^"]*"/g, '').replace(/(<ellipse cx="(?:63|122)"[^>]*) fill="#(?:23207A|241A48)"/g, '$1');
  assert.equal(drawing(art), drawing(logo));
});

test('a poke leans toward the side you poke: left leans left and right leans right, by the same amount', () => {
  const frame = css.match(/@keyframes poke\{20%\{rotate:([^;]+);/)[1];
  const at = (px) => Function(`return ${frame.replace(/var\(--px,0\)/g, `(${px})`).replace(/calc/g, '').replace(/deg/g, '')}`)();
  assert.ok(at(-1) <= -6, `left poke leans ${at(-1)}deg`);
  assert.ok(at(1) >= 6, `right poke leans ${at(1)}deg`);
  assert.equal(at(-1), -at(1), 'both sides lean the same amount');
});

test('HB-337: nothing is painted beside the time machine, so Belfy\'s yay bubble is never covered', () => {
  assert.doesNotMatch(css, /\.time-machine::(before|after)/, 'the time machine carries no label of its own');
});
