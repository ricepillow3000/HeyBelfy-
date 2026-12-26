import test from 'node:test';
import assert from 'node:assert/strict';
import { css, html, js } from './source.mjs';
import { declared } from './css.mjs';

test('HB-337: the page holds one pixel seal, not two', () => {
  const seals = html.match(/class="px-seal[^"]*"/g) ?? [];
  assert.equal(seals.length, 1, `found ${seals.length} px-seal sprites. Keep one and delete the other from index.html, style.css, app.js and the tests`);
  assert.doesNotMatch(css, /\bseal-r\b/, 'a seal-r rule is left in style.css. Delete every .seal-r rule');
  assert.doesNotMatch(html, /\bseal-r\b/, 'a seal-r sprite is left in index.html. Delete it');
});

test('HB-337: nothing says press me, and the old capsule message slot is gone: the time machine speaks for itself', () => {
  for (const [where, text] of [['index.html', html], ['style.css', css], ['app.js', js]]) assert.doesNotMatch(text, /press me/i, `${where} still says press me. The time machine needs no label: drop the words`);
  assert.doesNotMatch(css, /data-state=capsule/, 'style.css still styles the capsule message slot. The time machine writes to .capsule-line now');
});

test('HB-337: the time machine writes one small live line right after the privacy paragraph', () => {
  assert.match(html, /<p class="privacy">[\s\S]*?<\/p>\s*<p class="capsule-line" id="capsule-note" role="status"><\/p>/, 'the capsule line must sit directly after the privacy paragraph, empty, as a role=status line');
  const line = css.match(/\.capsule-line\{([^}]*)\}/)?.[1] ?? '';
  assert.match(line, /font-size:\.875rem/, '.capsule-line is set in the same small type as the privacy note');
  assert.match(js, /\.capsule-line/, 'app.js must write the day into .capsule-line');
});

test('John 2026-12-23: the little toys are tidy: the four photo files are on the desk, and the computer, ball, floppy and bin share one row in the stickers window', () => {
  const desk = html.match(/<nav class="desk-icons"[\s\S]*?<\/nav>/)[0];
  const row = html.match(/<article class="tile tile-stickers[\s\S]*?<\/article>/)[0].match(/<div class="toys">[\s\S]*?<\/div>/)[0];
  const toys = (part) => [...part.matchAll(/class="toy (?:toy-folder )?toy-(\w+)"/g)].map((m) => m[1]);
  assert.deepEqual(toys(desk), ['lab', 'nap', 'mirror', 'meetup']);
  assert.deepEqual(toys(row), ['pc', 'ball', 'floppy', 'bin']);
  assert.equal(toys(html).length, 8, 'and no toy sits anywhere else');
});

test('John 2026-12-25, and "more organized" from 2026-12-22: the four stickers that stay in their window fill one tidy grid, two across, with no gap left over', () => {
  const sheet = html.match(/<div class="sheet">[\s\S]*?<\/div>/)[0];
  assert.equal((sheet.match(/<button class="(gif|mountain)"/g) ?? []).length, 4);
  assert.equal(declared('.sheet')['grid-template-columns'], 'repeat(2,minmax(0,1fr))');
});
