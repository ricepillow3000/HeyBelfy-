import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js, blocks, outsideMedia } from './source.mjs';
import { readFileSync } from 'node:fs';
const sound = readFileSync(new URL('../sound.js', import.meta.url), 'utf8');
import { declared } from './css.mjs';

const hero = html.slice(html.indexOf('<section class="hero"'), html.indexOf('<section class="meet"'));
const DESK = '@media (min-width:80rem) and (min-height:35rem)';
const desk = blocks(css, DESK).join('\n');
const elsewhere = blocks(css, '@media').filter((b) => !desk.includes(b)).join('\n');
const ICONS = [['#meet', 'my room'], ['#founder', "john's note"], ['#email', 'join'], ['#updates', 'updates']];

test('four desktop icons sit on the hero desk, each a real link to a part of the page, drawn in pixels with a label under it', () => {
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



test('the icons only show on a big desktop screen, where the stickers are', () => {
  for (const sel of ['.desk-icons']) {
    assert.equal(declared(sel, outsideMedia).display, 'none', `${sel} hides on phones and tablets`);
    assert.equal(declared(sel, elsewhere).display, undefined, `${sel} is not shown by any other screen size`);
  }
  assert.ok(desk, 'the desktop block is there');
  assert.notEqual(declared('.desk-icons', desk).display ?? 'none', 'none', 'the icons show on a desktop');
});

test('John 2026-12-22, "mimic the icons": the icon labels are white with a 1px navy edge and no box behind them, like nostalgiasoup, and a focused icon gets the Win98 dotted ring', () => {
  const label = declared('.desk-icon span');
  assert.equal(label.color, 'var(--white)');
  assert.equal(label.background, undefined, 'no highlight box until the icon is picked');
  assert.equal(label['text-shadow'], '1px 0 var(--deep),-1px 0 var(--deep),0 1px var(--deep),0 -1px var(--deep)', 'a 1px navy edge on all four sides keeps the white words readable on the blue desk');
  assert.match(declared('.desk-icon:focus-visible').outline ?? '', /^1px dotted /);
});


test('John 2026-12-22, "remove the explorer tab": no Explorer pop-up anywhere, in the page, the styles, the scripts or the sounds', () => {
  for (const [name, text] of [['page', html], ['styles', css], ['script', js], ['sounds', sound]]) assert.doesNotMatch(text, /explorer/i, `the ${name} still has the Explorer box`);
});

test('John 2026-12-23: on a short laptop no sticker has to step aside, the harbor seal drifts down the margin with the others', () => {
  const block = css.match(/@media \(min-width:80rem\) and \(min-height:35rem\) and \(max-height:46\.24rem\)\{([\s\S]*?)\n\}/);
  assert.ok(block, 'the short laptop block is there');
  assert.doesNotMatch(block[1], /\.gif/);
  assert.match(html, /<button class="gif drift" type="button" aria-label="harbor seal GIF"/);
});
