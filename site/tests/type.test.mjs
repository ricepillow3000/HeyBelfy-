import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { blocks, css } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';

const at = (p) => new URL(`../${p}`, import.meta.url);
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

test('John 2026-12-23: the pixel face is gone so the page reads cozy: Figtree sets every word, a self hosted variable file with its own licence, loaded early and swapped in, beside the mono and Inter for the pills', () => {
  const faces = [...css.matchAll(/@font-face\{([^}]*)\}/g)].map((m) => m[1]);
  assert.equal(faces.length, 3, 'Figtree, Geist Mono and Inter');
  for (const f of faces) {
    assert.match(f, /font-display:swap/);
    assert.match(f, /format\("(truetype|woff2)"\)/);
    assert.ok(existsSync(at(f.match(/url\(([^)]+)\)/)[1])), 'the file is in the repo');
  }
  assert.match(faces.join(), /font-family:Figtree;src:url\(fonts\/Figtree\.ttf\)[^}]*font-weight:300 900/, 'the whole weight range of the variable file');
  assert.match(faces.join(), /font-family:"Geist Mono";src:url\(fonts\/GeistMono\.woff2\)[^}]*font-weight:100 900/);
  assert.match(declared(':root')['--sans'], /^Figtree,system-ui,/, 'a system fallback while the file loads');
  assert.match(declared('body')['font-family'] ?? declared('body').font, /var\(--sans\)/);
  for (const name of ['figtree', 'geistmono', 'inter']) assert.match(readFileSync(at(`licenses/OFL-${name}.txt`), 'utf8'), /SIL OPEN FONT LICENSE Version 1\.1/);
  assert.ok(['Figtree.ttf', 'GeistMono.woff2'].reduce((n, f) => n + statSync(at(`fonts/${f}`)).size, 0) < 90_000, 'the two word fonts stay under 90 KB, less than the 100 KB the three had');
});

test('John 2026-12-23: cozy means fewer fonts, so only the sans and the mono have names: no pixel face, no Tahoma, no handwriting', () => {
  assert.doesNotMatch(css, /Tahoma|Segoe|Verdana|Comic|cursive|--hand|--pixel|Pixelify|VT323/, 'the old body, handwriting, lcd and pixel fonts are gone');
  const used = new Set(rulesIn().flatMap((r) => [r.decls['font-family'], r.decls.font].filter(Boolean).flatMap((v) => v.match(/var\(--(\w+)\)/g) ?? [])));
  assert.deepEqual([...used].sort(), ['var(--mono)', 'var(--sans)']);
});

test('John 2026-12-23: title bars are bold Figtree, not pixels, so they are easy to read: 15px on a phone, 20px on a laptop', () => {
  for (const [rem, size] of [[PHONE, 15], [LAPTOP, 20]]) {
    const bar = face('.window-name', rem);
    assert.deepEqual([bar.size, bar.weight, bar.family], [size, '700', undefined], `${rem}rem wide, in the page font`);
  }
});

test('John 2026-12-23: the stickers lost their file names, so the mono face sets only the alarm digits, the time machine line, the taskbar clock and the status lines', () => {
  const mono = rulesIn().filter((r) => /var\(--mono\)/.test((r.decls['font-family'] ?? '') + (r.decls.font ?? ''))).flatMap((r) => r.sels).sort();
  assert.deepEqual(mono, ['.capsule-line', '.clock', '.status', '.tray-clock']);
  assert.equal(face('.clock', LAPTOP).size, 48);
  assert.equal(face('.clock', PHONE).size, 40);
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
      if (sel === 'h1' && rem === LAPTOP) assert.equal(declared('.hero-copy h1', blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n'))['font-size'], 'clamp(2.75rem,7.2svh,4.5rem)', 'John 2026-12-25: the laptop headline is 44 to 72px by the screen');
      else assert.equal(f.size, size, `${sel} at ${rem}rem wide`);
      assert.equal(f.weight, weight, `${sel} weight`);
      assert.equal(f.line, line, `${sel} line height, unitless`);
      assert.equal(f.track, track, `${sel} tracking`);
      assert.match(f.family ?? declaredAt('body', rem)['font-family'] ?? '', /var\(--sans\)|^$/);
    }
  }
});

test('bevels say their words in 16px sans at weight 500, and the pills in 18px at weight 500, in Inter', () => {
  assert.equal(declared('.bevel').font, '500 1rem/1 var(--sans)');
  assert.equal(declaredAt('.glossy', LAPTOP).font, '500 1.125rem/27px Inter,-apple-system,BlinkMacSystemFont,sans-serif');
  assert.equal(declaredAt('.glossy', LAPTOP).height, '40px', '40px to look at on a laptop, 44px to tap');
  assert.equal(declaredAt('.glossy', PHONE).height, '40px', '40px to look at on a phone, 44px to tap');
});

test('captions are 14px in the deep indigo, and the pill and bevel labels are never smaller than 15px', () => {
  assert.equal(declared('.caption').color, 'var(--deep)', 'a grey caption (60 percent ink) measures 3.4 to 1 on the ice and is not a logo colour, so captions are the deep indigo');
  for (const r of rulesIn()) {
    if (r.sels.some((s) => /\.(bevel|glossy|tab)\b/.test(s))) {
      const size = px(r.decls['font-size']);
      if (!Number.isNaN(size)) assert.ok(size >= 15, `${r.sels.join()} is ${size}px`);
    }
  }
});
