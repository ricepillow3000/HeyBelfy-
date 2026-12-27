import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared, declaredAt, rulesIn } from './css.mjs';

const LAPTOP = 90;
const PHONE = 23.4;
const px = (v) => (v?.endsWith('rem') ? parseFloat(v) * 16 : v?.endsWith('px') ? parseFloat(v) : NaN);

const face = (sel, rem) => {
  const d = declaredAt(sel, rem);
  const short = (d.font ?? '').match(/^(\d{3})\s+([\d.]+rem)(?:\/([\d.]+))?/);
  return {
    size: px(d['font-size'] ?? short?.[2]),
    weight: d['font-weight'] ?? short?.[1],
    line: (d['line-height'] ?? short?.[3])?.replace(/^round\(([\d.]+)em,1px\)$/, '$1'),
    track: d['letter-spacing'],
    family: d['font-family'] ?? d.font,
  };
};

test('John 2026-12-23: title bars are bold, not pixels, so they are easy to read: 15px on a phone, 20px on a laptop', () => {
  for (const [rem, size] of [[PHONE, 15], [LAPTOP, 20]]) {
    const bar = face('.window-name', rem);
    assert.deepEqual([bar.size, bar.weight, bar.family], [size, '700', undefined], `${rem}rem wide, in the page font`);
  }
});

test('the type scale: display, h2, h3, lede, body, caption on a laptop and on a phone', () => {
  const table = [
    ['h1', [72, 40], '600', '1.02', '-.035em'],
    ['h2', [44, 32], '600', '1.1', '-.025em'],
    ['h3', [20, 18], '600', '1.3', undefined],
    ['.lede', [20, 18], '400', '1.5', undefined],
    ['body', [17, 16], '400', '1.55', undefined],
    ['.caption', [14, 14], '400', '1.4', undefined],
  ];
  for (const [sel, [big, small], weight, line, track] of table) {
    for (const [rem, size] of [[LAPTOP, big], [PHONE, small]]) {
      const f = face(sel, rem);
      if (sel === 'h1' && rem === LAPTOP) assert.equal(declaredAt(sel, rem)['font-size'], 'var(--f)', 'the laptop headline is 64 to 112px by the screen');
      else assert.equal(f.size, size, `${sel} at ${rem}rem wide`);
      assert.equal(f.weight, weight, `${sel} weight`);
      assert.equal(f.line, line, `${sel} line height, unitless`);
      assert.equal(f.track, track, `${sel} tracking`);
      assert.match(f.family ?? declaredAt('body', rem)['font-family'] ?? '', /var\(--sans\)|^$/);
    }
  }
});

test('bevels say their words in 16px sans at weight 500, and the pills in 18px at weight 500, in the same font', () => {
  assert.equal(declared('.bevel').font, '500 1rem/1 var(--sans)');
  assert.equal(declaredAt('.glossy', LAPTOP).font, '500 1.125rem/27px var(--sans)');
  assert.equal(declaredAt('.glossy', LAPTOP).height, '40px', '40px to look at on a laptop, 44px to tap');
  assert.equal(declaredAt('.glossy', PHONE).height, '40px', '40px to look at on a phone, 44px to tap');
});

test('captions are 14px in the deep indigo, and the pill and bevel labels are never smaller than 15px', () => {
  assert.equal(declared('.caption').color, 'var(--label)', 'a grey caption (60 percent ink) measures 3.4 to 1 on the ice and is not a logo colour, so captions are the deep indigo');
  for (const r of rulesIn()) {
    if (r.sels.some((s) => /\.(bevel|glossy|tab)\b/.test(s))) {
      const size = px(r.decls['font-size']);
      if (!Number.isNaN(size)) assert.ok(size >= 15, `${r.sels.join()} is ${size}px`);
    }
  }
});
