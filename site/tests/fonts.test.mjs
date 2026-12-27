import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { html, css } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';

const at = (p) => new URL(`../${p}`, import.meta.url);

test('John 2026-12-27, "copy exactly that for the whole site": every word uses W95FA, the free copy of the dotted Windows letters, and words still show in MS Sans Serif or Arial while it loads', () => {
  assert.equal(declared(':root')['--sans'], 'W95FA,"W95FA stand-in","MS Sans Serif","Microsoft Sans Serif",Arial,Helvetica,sans-serif');
  assert.match(declared('body')['font-family'] ?? declared('body').font, /var\(--sans\)/);
  for (const r of rulesIn().filter((rule) => !rule.sels.includes('@font-face'))) {
    const font = `${r.decls['font-family'] ?? ''}${r.decls.font ?? ''}`;
    if (font) assert.match(font, /var\(--sans\)|inherit/, `${r.sels.join()} uses the one font`);
  }
  assert.deepEqual(css.match(/@font-face\s*\{[^}]*\}/g), ['@font-face{font-family:W95FA;font-display:swap;src:url(fonts/w95fa.woff) format("woff")}', '@font-face{font-family:"W95FA stand-in";src:local(Arial);size-adjust:92%;ascent-override:100%;descent-override:25%;line-gap-override:0%}']);
  assert.doesNotMatch(css, /--mono|--serif|--pixel|Figtree|Geist|Inter\b/);
});

test('the one font comes with its licence, and nothing of the older fonts is left behind', () => {
  assert.deepEqual(readdirSync(at('fonts')), ['w95fa.woff']);
  assert.deepEqual(readdirSync(at('licenses')), ['OFL-w95fa.txt']);
  assert.ok(statSync(at('fonts/w95fa.woff')).size < 12000, 'the font is a quick download');
  assert.doesNotMatch(readFileSync(at('_headers'), 'utf8'), /\/fonts\//);
  for (const page of ['index.html', 'privacy.html', 'terms.html', 'confirm.html']) {
    const words = readFileSync(at(page), 'utf8');
    assert.deepEqual(words.match(/fonts\/[^"]*/g), ['fonts/w95fa.woff'], page);
    assert.doesNotMatch(words, /Figtree|Geist/, page);
  }
  assert.match(html, /pixel art: hand drawn for HeyBelfy/);
});

test('status lines and the clocks stay small and readable', () => {
  for (const sel of ['.status', '.meta', '.tray-clock', '.capsule-line']) {
    const size = parseFloat(declaredAt(sel, 90)['font-size']) * 16;
    assert.ok(size >= 12 && size <= 18, `${sel} is ${size}px`);
  }
  assert.match(html, /<time class="tray-clock"/);
});

test('John 2026-12-27: the page never jumps while the dotted letters load: every page asks for them early', () => {
  for (const page of ['index', 'privacy', 'terms', 'confirm']) {
    const html = readFileSync(new URL(`../${page}.html`, import.meta.url), 'utf8');
    const early = html.indexOf('<link rel="preload" href="fonts/w95fa.woff" as="font" type="font/woff" crossorigin>');
    assert.ok(early > 0 && early < html.indexOf('<link rel="stylesheet"'), page);
  }
});
