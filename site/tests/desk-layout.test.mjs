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
  const main = declared('main:not(.legal)', desk);
  assert.equal(main.display, 'grid');
  const [left, a, gutter, b, right] = tracks(main['grid-template-columns']);
  assert.equal(left, right, 'the same desk margin on both sides, so the pair is centred');
  assert.equal(a, b, 'both window columns are the same width');
  const column = rem(a.match(/([\d.]+rem)\)?$/)?.[1]);
  assert.ok(column >= 28 && column <= 32, `each column is about 480px, like the blog: ${a}`);
  assert.ok(rem(gutter) > 0 && rem(gutter) <= 1.5, `a thin gutter between the columns: ${gutter}`);
  assert.equal(main.background, 'var(--desk)', 'the gutter is the desk, not a gap in it');
  assert.equal(declared('.hero', desk)['grid-area'], '1/1/2/-1', 'the hero strip is the whole desk top, so the icons keep their desk');
  for (const sel of ['.meet', '.bento', '.note']) assert.equal(declared(sel, desk).display, 'contents', `John 2026-12-23: the windows of ${sel} sit right on the desk grid`);
});

test('John 2026-12-25: the hero is an open desk with no window: the words, the form, Belfy, her pals and then the desk icons, in the order a screen reader needs', () => {
  assert.doesNotMatch(hero, /class="window|class="welcome/);
  const at = ['<div class="hero-copy">', '<h1 id="hero-title">', 'class="lede"', '<form class="waitlist"', 'id="email"', 'class="made-by"', 'class="privacy"', '<div class="stage">', 'class="win-logo"', '<div class="pals l">', 'class="mountain"', '<div class="pals r">', 'class="time-machine"', 'class="desk-icons"'].map((s) => hero.indexOf(s));
  assert.ok(at.every((i) => i >= 0), 'every part is there');
  assert.ok(at.every((i, n) => n === 0 || i > at[n - 1]), 'in the same order at every size');
});

test('John 2026-12-25: phones, tablets and laptops share one centred hero grid: words on top, Belfy in the middle row, one group of pals on each side of her and the form under her', () => {
  const spots = { '.hero-copy h1': '1/1/2/-1', '.hero-copy .lede': '2/1/3/-1', '.stage': '3/2', '.hero-copy .waitlist': '4/1/5/-1' };
  for (const [sel, area] of Object.entries(spots)) {
    assert.equal(declared(sel, outsideMedia)['grid-area'], area, sel);
    assert.equal(declared(sel, otherSizes + desk)['grid-area'], undefined, `${sel} stays there at every size`);
  }
  assert.deepEqual([declared('.pals')['grid-row'], declared('.pals.l')['grid-column'], declared('.pals.r')['grid-column']], ['3', '1', '3']);
});

test('John 2026-12-25: on a laptop the open hero runs across the whole desk, and the notes window opens over the right column under it, so it never covers the join button', () => {
  assert.equal(declared('.hero', desk)['grid-area'], '1/1/2/-1', 'the hero takes the whole first row');
  const notes = declared('.note>.win-founder', desk);
  assert.deepEqual([notes['grid-area'], notes.top, notes.left, notes.width, notes.margin], ['2/4', '0', '0', '30rem', '0'], 'an open notes window starts level with the first windows, on the right column');
  assert.equal(declared('.hero', desk).padding, '0 8rem', 'and keeps clear of the desk icons on both sides, so it stays centred');
  const nav = declared('.nav', desk);
  assert.equal(nav.position, 'absolute', 'the top bar takes no room, so the windows start at the top like the blog');
  assert.deepEqual([nav.background, nav['border-bottom']], ['none', '0'], 'no ice strip or line across the window tops: the wordmark and join sit right on the desk');
  assert.equal(declaredAt('.nav-links', 90).display, 'none', 'the two text links step aside: the desktop icons go to the same places');
  assert.equal(declared('.nav-links', blocks(css, '@media (min-width:80rem) and (max-height:34.99rem)').join('\n')).display, 'flex', 'a short laptop has no desk, so it keeps its top bar links');
  for (const kept of ['.wordmark', '.nav-join']) assert.notEqual(declared(kept, desk).display, 'none', `${kept} stays on the desk`);
});

test('John 2026-12-23: on a laptop the pitch windows fill both columns under the open desk with no hole and no overlap: problem beside fix, then mornings, then her day, and the ask last', () => {
  const area = (sel) => {
    const [top, left, bottom = top + 1, right = left + 1] = declared(sel, desk)['grid-area'].split('/').map(Number);
    return { top, left, bottom, right };
  };
  const cells = ['.tile-problem', '.tile-far', '.tile-alarm', '.day', '.tile-who', '.tile-sofar', '.tile-stickers', '.tile-why', '.tile-ask'].flatMap((sel) => {
    const { top, left, bottom, right } = area(sel);
    assert.equal(declared(sel, desk)['align-self'] ?? 'stretch', 'stretch', `${sel} stretches, so windows side by side end together`);
    return [2, 4].filter((column) => column >= left && column < right).flatMap((column) => Array.from({ length: bottom - top }, (_, i) => `${top + i}/${column}`));
  });
  assert.deepEqual(cells.sort(), [2, 3, 4, 5, 6, 7, 8].flatMap((row) => [2, 4].map((column) => `${row}/${column}`)));
  assert.deepEqual([area('.tile-problem').left, area('.tile-far').left], [2, 4], 'you read the problem first, then the fix beside it');
  assert.equal(area('.tile-ask').top, 8, 'the ask is the last window');
});

test('John 2026-12-23: on a laptop the bedroom art gets a big slot beside its words, and the desk, hallway and shelf share one row of three equal windows', () => {
  const bedroom = declared('.tile-alarm .tile-body', desk);
  assert.equal(bedroom.display, 'grid');
  assert.ok(rem(tracks(bedroom['grid-template-columns'])[1]) >= 30, 'the art is as wide as a whole column, never squeezed');
  const day = declared('.day', desk);
  assert.deepEqual([day.display, day['grid-template-columns'], declared('.day .tile', desk)['grid-column']], ['grid', 'repeat(3,minmax(0,1fr))', 'auto']);
  const row = html.slice(html.indexOf('<div class="day">'), html.indexOf('<article class="tile tile-who'));
  assert.deepEqual([...row.matchAll(/<article class="tile (tile-\w+)/g)].map((m) => m[1]), ['tile-study', 'tile-checkin', 'tile-cheer']);
});
