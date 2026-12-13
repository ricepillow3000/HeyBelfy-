import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, js, motion, blocks } from './source.mjs';
import { declared, keyframes } from './css.mjs';

test('blocks pinch and tilt back near the top and bottom edge with a scroll timeline only: flat across the middle, measured from the nav and the taskbar, no script, no filter, and only where motion is allowed and the browser can do it', () => {
  const guarded = blocks(motion, '@supports (animation-timeline:view())').join('\n');
  assert.match(guarded, /\.window,\.tile\{[^}]*animation:open ease-out both,edge-bend linear both;animation-timeline:view\(\),view\(block var\(--nav\) var\(--bar\)\);animation-range:entry 0% cover 30%,cover 0% cover 100%;animation-composite:replace,add\}/);
  const frames = keyframes('edge-bend');
  const at = (n) => frames.find((f) => f.at.includes(n))?.decls.transform;
  assert.ok(at(0) && at(100) && at(15) && at(85), 'bent at both ends, flat between');
  const flat = 'perspective(100rem) scaleX(1) rotateX(0deg)';
  assert.equal(at(15), flat);
  assert.equal(at(85), flat);
  for (const n of [0, 100]) {
    const [, pinch, tilt] = at(n).match(/^perspective\(100rem\) scaleX\(([\d.]+)\) rotateX\(-?([\d.]+)deg\)$/);
    assert.ok(pinch >= 0.97 && pinch < 1, 'pinches by 3 percent at most');
    assert.ok(tilt > 0 && tilt <= 6, 'tilts back a few degrees at most');
  }
  assert.ok(Math.sign(parseFloat(at(0).match(/rotateX\((-?[\d.]+)/)[1])) !== Math.sign(parseFloat(at(100).match(/rotateX\((-?[\d.]+)/)[1])), 'the top and the bottom edge tilt opposite ways');
  assert.doesNotMatch(js, /edge-bend|animation-timeline|ScrollTimeline/, 'no script');
  assert.doesNotMatch(css, /filter:\s*url|feDisplacementMap/, 'no displacement filter');
});

test('every decor layer that is bent or sits over the page is hidden from screen readers, never takes a tap and holds no text', () => {
  assert.match(html, /<div class="crt" aria-hidden="true"><\/div>/);
  assert.equal(declared('.crt')['pointer-events'], 'none');
  assert.equal(declared('.crt::after').content, '""');
  const curtain = declared('.meet::before');
  assert.equal(curtain['pointer-events'], 'none');
  assert.equal(curtain.content, '""');
  assert.match(curtain['clip-path'], /^ellipse\(/, 'a gentle barrel curve on the pixel curtain');
  assert.ok(css.includes('.meet::before,.join::before{'), 'the same curtain rule serves both bands');
});
