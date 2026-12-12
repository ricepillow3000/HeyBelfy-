import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js } from './source.mjs';
import { declared, rulesIn } from './css.mjs';

const tail = html.slice(html.lastIndexOf('</nav>'));

test('the glass is one fixed layer at the very end of the page, hidden from screen readers, over the taskbar and the menu, never taking a tap', () => {
  assert.match(tail, /<\/nav>\n<div class="crt" aria-hidden="true"><\/div>\n<\/body>/);
  const glass = declared('.crt');
  assert.deepEqual(Object.keys(glass).sort(), ['background', 'inset', 'pointer-events', 'position', 'z-index']);
  assert.equal(glass.position, 'fixed');
  assert.equal(glass.inset, '0');
  assert.equal(glass['pointer-events'], 'none');
  assert.ok(parseInt(glass['z-index']) > parseInt(declared('.taskbar')['z-index']), 'over the taskbar');
  assert.ok(parseInt(glass['z-index']) > parseInt(declared('.start-menu')['z-index']), 'and over the start menu');
  assert.doesNotMatch(css, /\.crt[^{]*\{[^}]*pointer-events:(?!none)/, 'never switched to take presses');
});

test('the glass reads as a curved tube: a soft shine, a faint diagonal sheen, scanlines at 3 percent, a barrel vignette that darkens toward the edges and corners, and a rounded dark bezel', () => {
  assert.doesNotMatch(css, /\.crt \.|\.bend|\.lines|--tube/);
  assert.doesNotMatch(html, /class="lines"|class="bend"|data-map=/);
  const paint = declared('.crt').background;
  assert.match(paint, /^radial-gradient\(ellipse 38% 24% at 17% 11%,rgba\(255,255,255,\.1\),rgba\(255,255,255,0\)\),linear-gradient\(112deg,rgba\(255,255,255,0\) 20%,rgba\(255,255,255,\.05\) 27%,rgba\(255,255,255,0\) 34%\),repeating-linear-gradient\(rgba\(20,28,51,0\) 0 1\.5px,rgba\(20,28,51,\.03\) 1\.5px 2px\),radial-gradient\(ellipse closest-side at 50% 50%,rgba\(20,28,51,0\) 62%,rgba\(20,28,51,\.2\) 100%\)$/);
  const scan = Number(paint.match(/rgba\(20,28,51,([\d.]+)\) 1\.5px 2px/)[1]);
  assert.ok(scan <= 0.03, 'scanlines at most 3 percent');
  const rim = Number(paint.match(/rgba\(20,28,51,([\d.]+)\) 100%/)[1]);
  assert.ok(rim <= 0.25, 'the vignette never darkens the corners more than a quarter');
  const edge = declared('.crt::after');
  assert.equal(edge.content, '""');
  assert.equal(edge.position, 'absolute');
  assert.equal(edge.inset, '0');
  assert.equal(edge['border-radius'], '1.5rem', 'rounded screen corners');
  assert.equal(edge['box-shadow'], '0 0 0 1.5rem var(--ink),inset 0 0 4.5rem rgba(20,28,51,.22)');
});

test('nothing in the glass moves: no animation, transition or keyframes on it, so no flicker, roll, pulse or moving glare', () => {
  for (const r of rulesIn(css).filter((r) => r.sels.some((s) => /(^|[ .])crt($|[ .:[])/.test(s)))) {
    assert.equal(Object.keys(r.decls).filter((k) => /animation|transition/.test(k)).length, 0, `${r.sels.join()} does not move`);
  }
  assert.doesNotMatch(css, /@keyframes [\w-]*(flicker|roll|scan|crt|glare|pulse)/i);
});

test('nothing a visitor can tap or read is bent: no displacement filter anywhere, no tap remap in the script', () => {
  assert.doesNotMatch(html, /feDisplacementMap|id="barrel"/);
  assert.doesNotMatch(css, /backdrop-filter|url\(#barrel\)/);
  assert.doesNotMatch(js, /elementFromPoint|redirected|drawnAt|dispatchEvent\(copy|new e\.constructor|pressedBox|pointerup', 'click'/);
});

test('the email field is a plain field under the glass: no remapped focus', () => {
  const input = declared('input');
  assert.equal(input.position, 'relative');
  assert.equal(input['z-index'], undefined, 'under the glass, not over it');
});
