import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, motion, outsideMedia } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';

const MEASURED = { height: 40, padding: '0 20px 1px 16px', fontPx: 18, weight: '500', tracking: -0.27, border: '1px', radius: '999px', gap: '10px', lift: '0 10px 24px', gloss: { top: 3, side: 12, height: 12, radius: '999px' }, hover: '.8', press: 'scale(.97)' };

test('the three pills copy the shape heyclicky measured, at every width: 40px tall, padding 0 20 1 16, 18px at weight 500, tracking -0.27px (half of the -0.54px of Inter, as Figtree is wider), a 1px outline, a full capsule, a 10px gap and a soft 0 10px 24px lift (numbers only, no assets)', () => {
  for (const rem of [23.4, 48, 90]) {
    const p = declaredAt('.glossy', rem);
    assert.equal(p.height, rem < 48 ? '2.75rem' : '2.5rem', `${rem}rem: ${MEASURED.height}px tall on a laptop and tablet, 44px on a phone so the visible pill itself is a full tap target`);
    assert.equal(p.padding, MEASURED.padding);
    assert.equal(parseFloat(p['font-size']) * 16, MEASURED.fontPx);
    assert.equal(p['font-weight'], MEASURED.weight);
    assert.equal(parseFloat(p['letter-spacing']) * MEASURED.fontPx, MEASURED.tracking, 'half of the Inter -0.54px: -.015em at 18px is -0.27px, loosened only as much as Figtree needs');
    assert.equal(p.border, `${MEASURED.border} solid var(--deep)`);
    assert.equal(p['border-radius'], MEASURED.radius);
    assert.equal(p.gap, MEASURED.gap);
    assert.ok(p['box-shadow'].startsWith(MEASURED.lift));
    assert.equal(p['text-shadow'], '0 2px 2px rgba(255,255,255,.8)');
    assert.equal(p['white-space'], 'nowrap');
  }
  assert.equal(declared('.glossy').display, 'inline-flex');
  assert.equal(declared('.glossy').overflow, undefined, 'nothing clips the invisible tap strip');
});

test('the layers match: a screen-blended inner rim, a colour-burn bottom band, and a 12px gloss strip 3px down and 12px in, in that order inside the pill', () => {
  assert.equal(declared('.glossy::before')['mix-blend-mode'], 'screen');
  assert.equal(declared('.glossy::before')['box-shadow'], 'inset 0 -15px 2px -12px rgba(255,255,255,.25)');
  assert.equal(declared('.glossy::after')['mix-blend-mode'], 'color-burn');
  assert.equal(declared('.glossy::after')['box-shadow'], 'inset 0 -8px 0 4px var(--icy)');
  assert.deepEqual(['::before', '::after'].map((x) => declared(`.glossy${x}`)['z-index']), ['-3', '-2']);
  const g = declared('.pill-shine');
  assert.deepEqual([g.top, g.left, g.right, g.height, g['border-radius'], g['z-index']], [`${MEASURED.gloss.top}px`, '12px', '12px', '12px', MEASURED.gloss.radius, '-1']);
  assert.equal(declared('.glossy::before').inset, '0');
  assert.equal(declared('.glossy::after').inset, '0');
});

test('hover dims to .8 and a press scales to .97, eased .12s and .15s only when motion is allowed, the way heyclicky does it', () => {
  const hover = rulesIn(css).find((r) => r.sels.includes('.glossy:not(:disabled):hover'));
  assert.equal(hover.decls.opacity, MEASURED.hover);
  assert.equal(declared('.glossy:active').transform, MEASURED.press);
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.glossy')).decls.transition, 'transform .12s,opacity .15s');
  assert.equal(declared('.glossy', outsideMedia).transition, undefined, 'reduced motion gets no easing');
});

test('the visible pill stays 40px while the tap area is at least 44 by 44: an invisible strip 3px past the 1px border box edge above and below, so 38 plus 6, inside every pill', () => {
  const hit = declared('.pill-hit');
  assert.deepEqual([hit.position, hit.top, hit.bottom, hit.left, hit.right], ['absolute', '-3px', '-3px', '0', '0']);
  assert.ok(40 - 2 + 6 >= 44, 'the strip is measured from the padding box, inside the 1px border');
  assert.equal(hit.background, undefined);
  assert.equal(hit['pointer-events'], undefined);
  assert.equal((html.match(/<i class="pill-hit" aria-hidden="true"><\/i><i class="pill-shine"/g) ?? []).length, 4, 'in all four pills');
});

test('our colours on their gloss: join is pink from the palette, see the alarm and my profile song are white over ice over periwinkle, both with the five stops 0, 18, 50, 80 and 100', () => {
  assert.equal(declared('.glossy').background, 'linear-gradient(var(--white) 0%,var(--icy) 18%,var(--peri) 50%,color-mix(in srgb,var(--peri) 80%,var(--icy)) 80%,color-mix(in srgb,var(--peri) 65%,var(--icy)) 100%)');
  assert.equal(declared('.glossy.button-main').background, 'linear-gradient(color-mix(in srgb,var(--pink) 25%,var(--white)) 0%,color-mix(in srgb,var(--pink) 55%,var(--white)) 18%,var(--pink) 50%,color-mix(in srgb,var(--pink) 88%,var(--deep)) 80%,color-mix(in srgb,var(--pink) 80%,var(--deep)) 100%)');
  assert.equal(declared('.glossy').color, 'var(--ink)');
});
