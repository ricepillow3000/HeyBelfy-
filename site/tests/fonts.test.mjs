import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { html, css } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';

const at = (p) => new URL(`../${p}`, import.meta.url);

test('John 2026-12-27, "copy exactly that for the whole site": every word asks for MS Sans Serif, then Microsoft Sans Serif, then Arial, and nothing has to download', () => {
  assert.equal(declared(':root')['--sans'], '"MS Sans Serif","Microsoft Sans Serif",Arial,Helvetica,sans-serif');
  assert.match(declared('body')['font-family'] ?? declared('body').font, /var\(--sans\)/);
  for (const r of rulesIn()) {
    const font = `${r.decls['font-family'] ?? ''}${r.decls.font ?? ''}`;
    if (font) assert.match(font, /var\(--sans\)|inherit/, `${r.sels.join()} uses the one font`);
  }
  assert.doesNotMatch(css, /@font-face|--mono|--serif|--pixel|Figtree|Geist|Inter\b/);
});

test('no font file, preload, licence or credit is left behind', () => {
  assert.equal(existsSync(at('fonts')), false);
  assert.equal(existsSync(at('licenses')), false);
  assert.doesNotMatch(readFileSync(at('_headers'), 'utf8'), /\/fonts\//);
  for (const page of ['index.html', 'privacy.html', 'terms.html', 'confirm.html']) {
    assert.doesNotMatch(readFileSync(at(page), 'utf8'), /fonts\/|OFL-|Figtree|Geist/, page);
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
