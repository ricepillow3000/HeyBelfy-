import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html } from './source.mjs';
import { rulesIn, declared, declaredAt } from './css.mjs';

const HEADINGS = ['h1', 'h2', '.hero-copy h1', '.say h2', '.tile-ask h2', '.legal h1', '.legal h2'];

test('John 2026-12-27, "the fonts exactly like the Nostalgia website": no words are squeezed, not the big headings and not the pills, and only the Windows98 strip up the side of the Start menu is tight like the picture he sent, for eyes only', () => {
  const tight = rulesIn().flatMap((r) => (parseFloat(r.decls['letter-spacing'] ?? '0') < 0 ? r.sels.map((s) => [s, r.decls['letter-spacing']]) : []));
  assert.deepEqual(tight, [['.start-menu>span', '-.03em']]);
  assert.match(html, /id="start-menu"[^>]*>\s*<span aria-hidden="true"><b>Windows<\/b>98<\/span>/, 'the strip is a little sign, never words to read');
  for (const rem of [23.4, 48, 90]) for (const sel of HEADINGS) assert.equal(declaredAt(sel, rem)['letter-spacing'], undefined, `${sel} at ${rem}rem`);
});

test('small words are never tight', () => {
  for (const sel of ['.window-name', '.clock', '.status', '.capsule-line', '.tile-note']) assert.ok(parseFloat(declared(sel)['letter-spacing'] ?? '0') >= 0, `${sel} is never tight`);
});

test('John 2026-12-27: the only words with more room are the bold ones, 1px for the letter drawn twice, and h3 and the lede read at normal spacing on every screen', () => {
  const wide = rulesIn().flatMap((r) => (parseFloat(r.decls['letter-spacing'] ?? '0') > 0 ? r.sels.map((s) => [s, r.decls['letter-spacing'], r.decls['text-shadow']]) : []));
  assert.deepEqual(wide, ['b', 'strong', '.chat dt', '.note-tab', '.cue', '.form-note', '.gallery h3', '.window-name', '.start'].map((sel) => [sel, '1px', '1px 0']));
  for (const rem of [23.4, 48, 90]) for (const sel of ['h3', '.lede', 'body']) assert.equal(declaredAt(sel, rem)['letter-spacing'], undefined, `${sel} at ${rem}rem`);
});
