import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js, motion } from './source.mjs';
import { declared, rulesIn } from './css.mjs';

const tail = html.slice(html.lastIndexOf('</nav>'));

test('the screen bends like glass: one fixed layer at the very end of the page, hidden from screen readers, over the taskbar and the menu, never taking a tap', () => {
  assert.match(tail, /<\/nav>\n<div class="crt" aria-hidden="true"><\/div>\n<\/body>/);
  const glass = declared('.crt');
  assert.deepEqual(Object.keys(glass).sort(), ['background', 'inset', 'pointer-events', 'position', 'z-index']);
  assert.equal(glass.position, 'fixed');
  assert.equal(glass.inset, '0');
  assert.equal(glass['pointer-events'], 'none');
  assert.ok(parseInt(glass['z-index']) > parseInt(declared('.taskbar')['z-index']), 'over the taskbar');
  assert.ok(parseInt(glass['z-index']) > parseInt(declared('.start-menu')['z-index']), 'and over the start menu');
  assert.deepEqual(rulesIn(motion).filter((r) => r.sels.some((s) => s.startsWith('.crt:') || s === '.crt')).map((r) => r.sels), [], 'the glass rules are plain css: the script switches the bend off for reduced motion');
});

test('the glass is quiet: one soft light reflection, one faint diagonal sheen and very faint scanlines, all static, plus a rounded screen edge with a soft dark vignette that stays out of the middle', () => {
  assert.doesNotMatch(css, /\.crt \.|\.bend|\.lines|--tube/);
  assert.doesNotMatch(html, /class="lines"|class="bend"|data-map=/);
  const paint = declared('.crt').background;
  assert.match(paint, /^radial-gradient\(ellipse 38% 24% at 17% 11%,rgba\(255,255,255,\.1\),rgba\(255,255,255,0\)\),linear-gradient\(112deg,rgba\(255,255,255,0\) 20%,rgba\(255,255,255,\.05\) 27%,rgba\(255,255,255,0\) 34%\),repeating-linear-gradient\(rgba\(20,28,51,0\) 0 1\.5px,rgba\(20,28,51,\.03\) 1\.5px 2px\)$/, 'a soft top left shine, a faint diagonal sheen, then hairline scanlines at 3 percent');
  const lines = [...paint.matchAll(/rgba\(20,28,51,([\d.]+)\)/g)].map((m) => Number(m[1]));
  assert.ok(Math.max(...lines) <= 0.04, 'scanlines barely there');
  const edge = declared('.crt::after');
  assert.equal(edge.content, '""');
  assert.equal(edge.position, 'absolute');
  assert.equal(edge.inset, '0');
  assert.equal(edge['border-radius'], '1.5rem', 'rounded screen corners');
  assert.equal(edge['box-shadow'], '0 0 0 1.5rem var(--ink),inset 0 0 4.5rem rgba(20,28,51,.22)', 'a dark bezel outside the rounded corners and a soft vignette inside the edge');
  const vignette = Number(edge['box-shadow'].match(/inset[^)]*rgba\(20,28,51,([\d.]+)\)/)[1]);
  assert.ok(vignette <= 0.25, 'the vignette never darkens the page more than a quarter at the very rim');
  assert.equal(declared('.crt').hasOwnProperty('box-shadow'), false, 'the filter layer itself carries no frame');
});

test('the glass only touches what is under it behind a feature check, so a browser that cannot do the filter shows the page flat, with no frame either', () => {
  assert.equal(declared('.crt', css.replace(/@supports[\s\S]*?\}\}/, '')).hasOwnProperty('backdrop-filter'), false);
  assert.match(css, /@supports \(backdrop-filter:url\(#barrel\)\)\{html\.warp \.crt\{backdrop-filter:url\(#barrel\)\}\}/);
});

test('the email field sits under the glass and bends with the page, and a remapped press still focuses it', () => {
  const input = declared('input');
  assert.equal(input.position, 'relative');
  assert.equal(input['z-index'], undefined, 'under the glass, not over it');
  assert.match(js, /if \(type === 'pointerdown'\) \(there\.closest\?\.\('button, a, input, textarea, select'\) \?\? there\)\.focus\?\.\(\);/, 'the remapped press focuses what it lands on, so typing works');
});
