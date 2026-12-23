import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, blocks, outsideMedia } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
const otherSizes = blocks(css, '@media').filter((b) => !desk.includes(b)).join('\n');
const hero = html.slice(html.indexOf('<section class="hero"'), html.indexOf('<section class="meet"'));
const tracks = (v = '') => v.split(/\s+(?![^(]*\))/);
const rem = (v) => (/^[\d.]+rem$/.test(v) ? parseFloat(v) : NaN);

test('John 2026-12-22, "not a list that just goes down": on a laptop the windows sit side by side in two equal columns with a thin gutter, centred like the Win98 blog', () => {
  const main = declared('main', desk);
  assert.equal(main.display, 'grid');
  const [left, a, gutter, b, right] = tracks(main['grid-template-columns']);
  assert.equal(left, right, 'the same desk margin on both sides, so the pair is centred');
  assert.equal(a, b, 'both window columns are the same width');
  const column = rem(a.match(/([\d.]+rem)\)?$/)?.[1]);
  assert.ok(column >= 28 && column <= 32, `each column is about 480px, like the blog: ${a}`);
  assert.ok(rem(gutter) > 0 && rem(gutter) <= 1.5, `a thin gutter between the columns: ${gutter}`);
  assert.equal(main.background, 'var(--desk)', 'the gutter is the desk, not a gap in it');
  assert.equal(declared('.hero', desk)['grid-column'], '1/-1', 'the hero strip is the whole desk top, so the stickers and icons keep their desk');
  assert.equal([declared('.meet', desk).display, declared('.bento', desk).display].join(), 'contents,contents', 'John 2026-12-23: the room windows sit right on the desk grid, so they fill both columns from the top');
  assert.equal(declared('.note', desk)['grid-area'], '6/2/7/5', 'the notes section is the last row, across both columns, and only its closing words show until the notes window opens');
});

test('John 2026-12-22, replicate nostalgiasoup: the hero words, Belfy, her toys and the join form live in one "welcome - notepad" window, the first window top left', () => {
  const win = hero.match(/<div class="welcome">\s*<div class="window-bar"><span class="window-name">welcome<\/span>(?:<i aria-hidden="true"><\/i>){3}<\/div>\s*<div class="welcome-page">([\s\S]*)<\/div>\s*<\/div>\s*<nav class="desk-icons"/);
  assert.ok(win, 'a welcome window: the same title bar as the room windows, then its white page, then the desk icons outside it');
  const page = win[1];
  const at = ['<div class="hero-copy">', '<h1 id="hero-title">', 'class="lede"', '<form class="waitlist"', 'id="email"', 'class="made-by"', 'class="privacy"', '<div class="stage">', 'class="win-logo"', '<div class="capsule">', 'class="mountain"', 'class="nokia"'].map((s) => page.indexOf(s));
  assert.ok(at.every((i) => i >= 0), 'the headline, line, form, made-by, privacy, Belfy and her toys are all inside the page');
  assert.ok(at.every((i, n) => n === 0 || i > at[n - 1]), 'in the same order as before, so phones read them the same');
  assert.doesNotMatch(page, /class="desk-icons"|class="gifs"/, 'the icons and stickers stay on the desk, not in the window');
  for (const strip of ['.welcome>.window-bar::after', '.welcome>.window-bar .window-name::after', '.welcome-page::after']) assert.ok(declared(strip).content, `${strip} draws the same notepad chrome as the other windows`);
  assert.match(declared('.welcome>.window-bar::after').content, /file edit search help/);
  assert.match(declared('.welcome>.window-bar .window-name::after').content, /- notepad/);
});

test('John 2026-12-22, replicate nostalgiasoup: phones and tablets keep today\'s hero, only a laptop opens the welcome window', () => {
  for (const wrap of ['.welcome', '.welcome-page']) {
    assert.equal(declared(wrap, outsideMedia).display, 'contents', `${wrap} adds no box on a phone or tablet, so the hero grid is untouched`);
    assert.equal(declared(wrap, otherSizes).display, undefined, `${wrap} only changes on a laptop`);
    assert.notEqual(declared(wrap, desk).display ?? 'contents', 'contents', `${wrap} is a real box on a laptop`);
  }
  assert.equal(declared('.welcome>.window-bar', outsideMedia).display, 'none', 'no title bar on a phone');
  assert.notEqual(declared('.welcome>.window-bar', desk).display ?? 'none', 'none', 'the title bar shows on a laptop');
});

test('John 2026-12-22, replicate nostalgiasoup, and John 2026-12-23: on a laptop both columns start at the top of the page, welcome on the left, the bedroom beside it on the right, and the notes window opens over the right column', () => {
  assert.equal(declared('.hero', desk)['grid-template-columns'], 'subgrid', 'the hero lines up with the two window columns');
  assert.equal(declared('.welcome', desk)['grid-column'], '2', 'the welcome window is the first window of the left column');
  assert.equal(declared('.tile-alarm', desk)['grid-area'], '1/4', 'the bedroom starts in the top row, beside the welcome window');
  assert.equal(declared('.meet>h2', desk)['grid-area'], '2/2', 'the rooms heading stacks under the welcome window');
  const notes = declared('.note>.win-founder', desk);
  assert.deepEqual([notes.top, notes.left, notes.width, notes.margin], ['calc(var(--section) / 2)', 'calc(50% + .625rem)', '30rem', '0'], 'an open notes window sits on the right column, its top lined up with the welcome window');
  assert.equal(declared('.hero', desk).padding, 'calc(var(--section) / 2) 0 0', 'the welcome window starts the same half gap down as the notes window');
  assert.equal(declared('.note', desk)['padding-top'], undefined, 'so both window tops line up');
  const nav = declared('.nav', desk);
  assert.equal(nav.position, 'absolute', 'the top bar takes no room, so the windows start at the top like the blog');
  assert.deepEqual([nav.background, nav['border-bottom']], ['none', '0'], 'no ice strip or line across the window tops: the wordmark and join sit right on the desk');
  assert.equal(declaredAt('.nav-links', 90).display, 'none', 'the two text links step aside: the desktop icons go to the same places');
  assert.equal(declared('.nav-links', blocks(css, '@media (min-width:80rem) and (max-height:34.99rem)').join('\n')).display, 'flex', 'a short laptop has no desk, so it keeps its top bar links');
  for (const kept of ['.wordmark', '.nav-join']) assert.notEqual(declared(kept, desk).display, 'none', `${kept} stays on the desk`);
});

test('John 2026-12-22: in the left column the bedroom is a full width window with its art stacked under the words and the desk and shelf share a row; the hallway is a full column window in the right column', () => {
  assert.equal(declared('.tile-alarm', desk)['grid-area'], '1/4', 'the bedroom fills the top of the right column');
  assert.equal(declared('.tile-checkin', desk)['grid-area'], '2/4/5', 'the hallway fills the right column, under the bedroom');
  assert.deepEqual([declared('.tile-study', desk)['grid-area'] + ' ' + declared('.tile-cheer', desk)['grid-area'], declared('.tile-study', desk)['justify-self'], declared('.tile-cheer', desk)['justify-self']], ['4/2 4/2', 'start', 'end'], 'the desk and shelf share a row in the left column, under the rooms heading');
  assert.equal(declared('.tile-alarm .tile-body', desk).display, 'flex', 'the bedroom stacks, so its art is not squeezed into a side slot');
});

