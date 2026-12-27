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
const ICONS = [['#alarm', 'my room', 'img/desk-room.svg'], ['#founder', 'our notes', 'img/desk-note.svg'], ['#updates', 'updates', 'img/desk-updates.svg']];

test('John 2026-12-23: three desktop icons sit on the hero desk, each a real link to a part of the page with a label under it, and "my room" opens her bedroom because the pitch comes first now; John 2026-12-27, "copy exactly how the Windows 98 logos look": each wears its own 32px picture', () => {
  const nav = hero.match(/<nav class="desk-icons" aria-label="Desktop">([\s\S]*?)<\/nav>/);
  assert.ok(nav, 'the icons live in one named nav on the hero');
  const icons = [...nav[1].matchAll(/<a class="desk-icon" href="([^"]+)"><img ([^>]*)><span>([^<]+)<\/span><\/a>/g)];
  assert.equal([...html.matchAll(/class="desk-icon"/g)].length, 3, 'three and no more');
  assert.deepEqual(icons.map((m) => [m[1], m[3].replace('&#39;', "'"), m[2].match(/src="([^"]+)"/)[1]]), ICONS);
  for (const [, href, attrs] of icons) {
    assert.match(html, new RegExp(`id="${href.slice(1)}"`), `${href} is a real place on the page`);
    assert.match(attrs, / alt="" /, 'the label speaks, the art stays quiet');
    assert.match(attrs, / width="32" height="32" /);
  }
  assert.equal(declared('.desk-icon img')['image-rendering'], 'pixelated', 'the dots stay crisp');
});



test('the icons only show on a big desktop screen', () => {
  for (const sel of ['.desk-icons']) {
    assert.equal(declared(sel, outsideMedia).display, 'none', `${sel} hides on phones and tablets`);
    assert.equal(declared(sel, elsewhere).display, undefined, `${sel} is not shown by any other screen size`);
  }
  assert.ok(desk, 'the desktop block is there');
  assert.notEqual(declared('.desk-icons', desk).display ?? 'none', 'none', 'the icons show on a desktop');
});

test('John 2026-12-22, "mimic the icons": the icon labels have no box behind them, like nostalgiasoup (2026-12-26: ink on the light desk, cream on the dark one, so only the cream ones keep their navy edge), and a focused icon gets the Win98 dotted ring', () => {
  const label = declared('.desk-icon span');
  assert.equal(label.color, 'var(--lit)');
  assert.equal(label.background, undefined, 'no highlight box until the icon is picked');
  assert.equal(label['text-shadow'], undefined, 'plain words, no edge');
  assert.match(declared('[data-mode=dark] .desk-icon span', blocks(css, '@media screen').join('\n'))['text-shadow'], /var\(--deep\)/);
  assert.match(declared('.desk-icon:focus-visible').outline ?? '', /^1px dotted /);
});


test('John 2026-12-22, "remove the explorer tab": no Explorer pop-up anywhere, in the page, the styles, the scripts or the sounds', () => {
  for (const [name, text] of [['page', html], ['styles', css], ['script', js], ['sounds', sound]]) assert.doesNotMatch(text, /explorer/i, `the ${name} still has the Explorer box`);
});

test('John 2026-12-23: the stickers live together in one stickers window under the pitch, not loose on the desk, so every screen shows all of them', () => {
  const from = html.indexOf('<article class="tile tile-stickers');
  const sheet = html.slice(from, html.indexOf('</article>', from));
  const names = ['baby seal', 'harbor seal', 'ribbon seal pup', 'fur seal pup', 'seal on sand', 'hooded seal pup', 'spotted seal pup', 'alarm clock', 'swimming seal'];
  assert.deepEqual([...sheet.matchAll(/<button class="gif" type="button" aria-label="([^"]+) GIF"/g)].map((m) => m[1]), names);
  assert.equal([...html.matchAll(/class="gif\b/g)].length, names.length, 'no sticker is left anywhere else');
  const hidden = rulesIn().filter((r) => /none|hidden/.test([r.decls.display, r.decls.visibility].join(' ')) && r.sels.some((s) => /\.(gif|sheet|tile-stickers)(?![\w-])/.test(s)));
  assert.deepEqual(hidden, [], 'no screen size hides one');
});
