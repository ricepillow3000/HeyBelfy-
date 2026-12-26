import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js, blocks, outsideMedia } from './source.mjs';
import { readFileSync } from 'node:fs';
const sound = readFileSync(new URL('../sound.js', import.meta.url), 'utf8');
import { declared, rulesIn } from './css.mjs';

const hero = html.slice(html.indexOf('<section class="hero"'), html.indexOf('<section class="meet"'));
const DESK = '@media (min-width:80rem) and (min-height:35rem)';
const desk = blocks(css, DESK).join('\n');
const elsewhere = blocks(css, '@media').filter((b) => !desk.includes(b)).join('\n');
const ICONS = [['#alarm', 'my room'], ['#founder', "john's note"], ['#email', 'join'], ['#updates', 'updates']];

test('John 2026-12-23: four desktop icons sit on the hero desk, each a real link to a part of the page, drawn in pixels with a label under it, and "my room" opens her bedroom because the pitch comes first now', () => {
  const nav = hero.match(/<nav class="desk-icons" aria-label="Desktop">([\s\S]*?)<\/nav>/);
  assert.ok(nav, 'the icons live in one named nav on the hero');
  const icons = [...nav[1].matchAll(/<a class="desk-icon" href="([^"]+)"><svg ([^>]*)>([\s\S]*?)<\/svg><span>([^<]+)<\/span><\/a>/g)];
  assert.deepEqual(icons.map((m) => [m[1], m[4].replace('&#39;', "'")]), ICONS);
  for (const [, href, attrs, art] of icons) {
    assert.match(html, new RegExp(`id="${href.slice(1)}"`), `${href} is a real place on the page`);
    assert.match(attrs, /aria-hidden="true"/, 'the label speaks, the art stays quiet');
    assert.match(attrs, /shape-rendering="crispEdges"/);
    assert.equal(art.replace(/<rect [^>]*\/>/g, ''), '', 'hand-made rect pixels only');
  }
});



test('the icons only show on a big desktop screen', () => {
  for (const sel of ['.desk-icons']) {
    assert.equal(declared(sel, outsideMedia).display, 'none', `${sel} hides on phones and tablets`);
    assert.equal(declared(sel, elsewhere).display, undefined, `${sel} is not shown by any other screen size`);
  }
  assert.ok(desk, 'the desktop block is there');
  assert.notEqual(declared('.desk-icons', desk).display ?? 'none', 'none', 'the icons show on a desktop');
});

test('John 2026-12-22, "mimic the icons", and 2026-12-25: the icon labels are plain ink on the light desk with no box behind them, and a focused icon gets the Win98 dotted ring', () => {
  const label = declared('.desk-icon span');
  assert.equal(label.color, 'var(--ink)');
  assert.equal(label.background, undefined, 'no highlight box until the icon is picked');
  assert.equal(label['text-shadow'], undefined, 'ink reads on the light desk without an edge');
  assert.match(declared('.desk-icon:focus-visible').outline ?? '', /^1px dotted /);
});


test('John 2026-12-22, "remove the explorer tab": no Explorer pop-up anywhere, in the page, the styles, the scripts or the sounds', () => {
  for (const [name, text] of [['page', html], ['styles', css], ['script', js], ['sounds', sound]]) assert.doesNotMatch(text, /explorer/i, `the ${name} still has the Explorer box`);
});

test('John 2026-12-25: four stickers live together in one window under the pitch and four sit beside Belfy, and no screen size hides the ones in the window', () => {
  const from = html.indexOf('<article class="tile tile-stickers');
  const sheet = html.slice(from, html.indexOf('</article>', from));
  const names = ['harbor seal', 'ribbon seal pup', 'seal on sand', 'alarm clock'];
  assert.deepEqual([...sheet.matchAll(/<button class="gif" type="button" aria-label="([^"]+) GIF"/g)].map((m) => m[1]), names);
  assert.equal([...hero.matchAll(/class="gif\b/g)].length, 4);
  assert.equal([...html.matchAll(/class="gif\b/g)].length, 8, 'no sticker is left anywhere else');
  const hidden = rulesIn().filter((r) => /none|hidden/.test([r.decls.display, r.decls.visibility].join(' ')) && r.sels.some((s) => /\.(gif|sheet|tile-stickers)(?![\w-])/.test(s) && !/^\.pals /.test(s)));
  assert.deepEqual(hidden, []);
});
