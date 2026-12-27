import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html } from './source.mjs';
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
    shadow: d['text-shadow'],
    family: d['font-family'] ?? d.font,
  };
};

test('John 2026-12-23: title bars are bold, not pixels, so they are easy to read; John 2026-12-27: 13px on every screen, like the Nostalgia website, and bold the Windows 98 way, each letter drawn twice 1px apart', () => {
  for (const [rem, size] of [[PHONE, 13], [LAPTOP, 13]]) {
    const bar = face('.window-name', rem);
    assert.deepEqual([bar.size, bar.weight, bar.shadow, bar.track, bar.family], [size, '400', '1px 0', '1px', undefined], `${rem}rem wide, in the page font`);
  }
});

test('John 2026-12-27, headings bold, the rest normal, body 16px on every screen: the type scale: display, h2, h3, lede, body, caption on a laptop and on a phone', () => {
  const table = [
    ['h1', [72, 40], '700', '1.02', undefined],
    ['h2', [44, 32], '700', '1.1', undefined],
    ['h3', [20, 18], '700', '1.3', undefined],
    ['.lede', [20, 18], '400', '1.5', undefined],
    ['body', [16, 16], '400', '1.55', undefined],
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

test('John 2026-12-27, only normal and bold: bevels say their words in 16px at normal weight, and the pills in 18px at normal weight, in the same font', () => {
  assert.equal(declared('.bevel').font, '400 1rem/1 var(--sans)');
  assert.equal(declaredAt('.glossy', LAPTOP).font, '400 1.125rem/27px var(--sans)');
  assert.equal(declaredAt('.glossy', LAPTOP).height, '40px', '40px to look at on a laptop, 44px to tap');
  assert.equal(declaredAt('.glossy', PHONE).height, '40px', '40px to look at on a phone, 44px to tap');
});

test('captions are 14px in the deep indigo, and the pill and bevel labels are never smaller than 15px, but for the little × that shuts a pop-up, which has a spoken name instead of words', () => {
  assert.equal(declared('.caption').color, 'var(--label)', 'a grey caption (60 percent ink) measures 3.4 to 1 on the ice and is not a logo colour, so captions are the deep indigo');
  const shut = '.photo .window-bar .bevel';
  const marks = [...html.matchAll(/<dialog class="window photo[^>]*>\s*<div class="window-bar">([\s\S]*?)<\/div>/g)].flatMap((m) => m[1].match(/<button[\s\S]*?<\/button>/g));
  assert.equal(marks.length, 6);
  for (const mark of marks) assert.match(mark, /^<button class="bevel" type="button" aria-label="Close [^"]+">×<\/button>$/);
  for (const r of rulesIn()) {
    if (r.sels.join() !== shut && r.sels.some((s) => /\.(bevel|glossy|tab)\b/.test(s))) {
      const size = px(r.decls['font-size']);
      if (!Number.isNaN(size)) assert.ok(size >= 15, `${r.sels.join()} is ${size}px`);
    }
  }
});
