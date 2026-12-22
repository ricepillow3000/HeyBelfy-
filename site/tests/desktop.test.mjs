import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, blocks, outsideMedia } from './source.mjs';
import { declared } from './css.mjs';
import { boot, node } from './boot.mjs';

const hero = html.slice(html.indexOf('<section class="hero"'), html.indexOf('<section class="meet"'));
const DESK = '@media (min-width:80rem) and (min-height:35rem)';
const desk = blocks(css, DESK).join('\n');
const elsewhere = blocks(css, '@media').filter((b) => !desk.includes(b)).join('\n');
const ICONS = [['#meet', 'my room'], ['#founder', "john's note"], ['#email', 'join']];

test('three desktop icons sit on the hero desk, each a real link to a part of the page, drawn in pixels with a label under it', () => {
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
  assert.ok(hero.indexOf('class="desk-icons"') < hero.indexOf('<div class="gifs">'), 'the sticker row stays last');
});

test('John 2026-12-22, "like the link i send": the Explorer box is a small pop-up like nostalgiasoup, one working close button, the tag line on the left and a small OK', () => {
  const win = hero.match(/<div class="window explorer" role="dialog" aria-labelledby="explorer-name">([\s\S]*?)<\/div>\s*<\/div>/);
  assert.ok(win, 'a window on the hero, named by its title bar');
  assert.match(win[1], /<div class="window-bar"><span class="window-name" id="explorer-name">Explorer<\/span><button class="bevel x" type="button" aria-label="close Explorer"><\/button><\/div>/, 'only a close button in the title bar, like the reference');
  assert.match(win[1], /<p>seals \| liminal \| nostalgia<\/p>/);
  assert.match(win[1], /<button class="bevel" type="button">OK<\/button>/);
  assert.doesNotMatch(win[1], /glossy/, 'the OK is a bevel, not a pill');
  assert.equal(declared('.explorer .window-body')['text-align'], 'left', 'the tag line reads from the left');
  assert.ok(parseFloat(declared('.explorer').width) <= 16, 'a small pop-up, not a big panel');
  assert.match(declared('.explorer', desk).bottom ?? 'none', /none|^$/, 'it floats up on the desk, not tucked in a corner');
});

test('John 2026-12-22, "move the Explorer tab middle" then "move it up": on a laptop the pop-up rides in Belfy\'s row, just past the phone, so it shows on the first screen and moves with her at every size', () => {
  const box = declared('.explorer', desk);
  assert.equal(box['grid-row'], '4', 'pinned to the row Belfy floats in, like the desktop icons');
  assert.equal(box['grid-column'], '1/-1');
  assert.match(box.left ?? '', /^calc\(50% \+ var\(--belfy\) \/ 2 \+ [\d.]+rem\)$/, 'measured from the middle past Belfy, so it never sits on her');
  assert.equal(box.right, undefined, 'not pinned to the right edge');
  assert.doesNotMatch(box.top ?? '', /100%/, 'not below the hero any more, so no scroll is needed to see it');
});

test('the icons and the Explorer box only show on a big desktop screen, where the stickers are', () => {
  for (const sel of ['.desk-icons', '.explorer']) {
    assert.equal(declared(sel, outsideMedia).display, 'none', `${sel} hides on phones and tablets`);
    assert.equal(declared(sel, elsewhere).display, undefined, `${sel} is not shown by any other screen size`);
  }
  assert.ok(desk, 'the desktop block is there');
  assert.notEqual(declared('.desk-icons', desk).display ?? 'none', 'none', 'the icons show on a desktop');
  assert.notEqual(declared('.explorer:not([hidden])', desk).display ?? 'none', 'none', 'the box shows on a desktop until it is closed');
  assert.equal(declared('.explorer', desk).display, undefined, 'nothing shows a closed box again');
});

test('the icon labels are white on a dark box, and a focused icon gets the Win98 dotted ring', () => {
  const label = declared('.desk-icon span');
  assert.equal(label.color, 'var(--white)');
  assert.ok(label.background, 'the label sits on its own box, so it reads on any desktop colour');
  assert.match(declared('.desk-icon:focus-visible').outline ?? '', /^1px dotted /);
});

for (const which of ['OK', 'the close button']) test(`pressing ${which} hides the Explorer box for this visit, and saves nothing`, () => {
  const box = node();
  const ok = node();
  const x = node();
  const storage = {};
  boot({ storage, pieces: { '.explorer': box, '.explorer .bevel': ok }, lists: { '.explorer .bevel': [x, ok] } });
  const saved = JSON.stringify(storage);
  assert.notEqual(box.hidden, true, 'it starts open');
  (which === 'OK' ? ok : x).fire('click');
  assert.equal(box.hidden, true, `${which} closes it`);
  assert.equal(JSON.stringify(storage), saved, 'nothing is remembered, so it comes back next visit');
});
