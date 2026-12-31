import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, blocks } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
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

test('John 2026-12-22, replicate nostalgiasoup, and John 2026-12-23: the hero words, Belfy, her time machine and the join form live in one "welcome - notepad" window, the first window at the top', () => {
  const win = hero.match(/<div class="welcome">\s*<div class="window-bar"><span class="window-name">welcome<\/span>(?:<i aria-hidden="true"><\/i>){3}<\/div>\s*<p class="made-by">[^\n]*<\/p>\s*<div class="welcome-page">([\s\S]*)<\/div>\s*<\/div>\s*<nav class="desk-icons"/);
  assert.ok(win, 'a welcome window: the same title bar as the room windows, then who made her, then its white page, then the desk icons outside it');
  const page = win[1];
  const at = ['<div class="hero-copy">', '<h1 id="hero-title">', 'class="lede"', '<form class="waitlist"', 'id="email"', 'class="privacy"', '<div class="stage">', 'class="win-logo"', '<div class="capsule">', 'class="time-machine"'].map((s) => page.indexOf(s));
  assert.ok(at.every((i) => i >= 0), 'the headline, line, form, privacy, Belfy and her time machine are all inside the page');
  assert.ok(at.every((i, n) => n === 0 || i > at[n - 1]), 'in the same order as before, so phones read them the same');
  assert.doesNotMatch(page, /class="desk-icons"|class="gif\b|class="mountain"/, 'the icons stay on the desk and the stickers in their own window');
  for (const strip of ['.welcome>.window-bar .window-name::after', '.welcome-page::after']) assert.ok(declared(strip).content, `${strip} draws the same notepad chrome as the other windows`);
  const made = declared('.made-by');
  assert.equal(made['z-index'], undefined, 'a desktop photo dropped on the names stays on top');
  assert.equal(declared('.made-by:has(:focus-visible)')['z-index'], '1', 'the dotted keyboard outline around the names shows over the title bar and the page');
  assert.deepEqual([made.position, made.top, declared('.made-by a')['min-height']], [undefined, undefined, '2.75rem'], 'John 2026-12-29, "fix it", the strip takes its own room and grows with the words, so it can never cover the headline; John 2026-12-27: "made by john, mj & ritojit, college students", with 40px faces, fills the strip under the title bar, where the pretend file menu was');
  assert.match(declared('.welcome>.window-bar .window-name::after').content, /- notepad/);
});

test('John 2026-12-23: on a laptop the welcome window is one wide window across both columns, so a visitor gets it in the first seconds, and the notes pop up in the middle of the screen since 2026-12-27', () => {
  assert.equal(declared('.hero', desk)['grid-template-columns'], 'subgrid', 'the hero lines up with the two window columns');
  assert.equal(declared('.welcome', desk)['grid-column'], '2/5', 'from the left edge of the left column to the right edge of the right one');
  assert.equal(tracks(declaredAt('.welcome-page', 90)['grid-template'].split('/')[1]).length, 2, 'words on the left, Belfy in her room on the right');
  const notes = declared('.win-founder.open', desk);
  assert.deepEqual([notes.position, notes.top, notes.left, notes.width, notes.margin], ['fixed', undefined, undefined, '40rem', 'auto'], 'an open notes window sits in the middle of the screen');
  assert.equal(declared('main:not(.legal)', desk)['padding-block'].split(' ')[0], '1.25rem', 'the welcome window starts one gap down');
  assert.equal(declared('.hero', desk).padding, '0', 'and the hero adds nothing to it');
  const nav = declared('.nav', desk);
  assert.equal(nav.position, 'absolute', 'the top bar takes no room, so the windows start at the top like the blog');
  assert.deepEqual([nav.background, nav['border-bottom']], ['none', '0'], 'no ice strip or line across the window tops: the wordmark and the light switch sit right on the desk');
  assert.equal(declaredAt('.nav-links', 90).display, 'none', 'the two text links step aside: the desktop icons go to the same places');
  assert.equal(declared('.nav-links', blocks(css, '@media (min-width:80rem) and (max-height:34.99rem)').join('\n')).display, 'flex', 'a short laptop has no desk, so it keeps its top bar links');
  for (const kept of ['.wordmark', '.mode-switch']) assert.notEqual(declared(kept, desk).display, 'none', `${kept} stays on the desk`);
});

test('John 2026-12-23: on a laptop the pitch windows fill both columns under the welcome window with no hole and no overlap: problem beside fix, then so far (John 2026-12-27), then mornings, then her day, and the ask last', () => {
  const area = (sel) => {
    const [top, left, bottom = top + 1, right = left + 1] = declared(sel, desk)['grid-area'].split('/').map(Number);
    return { top, left, bottom, right };
  };
  const cells = ['.tile-problem', '.tile-far', '.days-title', '.tile-alarm', '.day', '.tile-who', '.tile-sofar', '.tile-stickers', '.tile-why', '.tile-ask'].flatMap((sel) => {
    const { top, left, bottom, right } = area(sel);
    assert.equal(declared(sel, desk)['align-self'] ?? 'stretch', 'stretch', `${sel} stretches, so windows side by side end together`);
    return [2, 4].filter((column) => column >= left && column < right).flatMap((column) => Array.from({ length: bottom - top }, (_, i) => `${top + i}/${column}`));
  });
  assert.deepEqual(cells.sort(), [2, 3, 4, 5, 6, 7, 8, 9].flatMap((row) => [2, 4].map((column) => `${row}/${column}`)));
  assert.deepEqual([area('.tile-problem').left, area('.tile-far').left], [2, 4], 'you read the problem first, then the fix beside it');
  assert.deepEqual(['.tile-sofar', '.days-title', '.tile-alarm', '.day', '.tile-who'].map((sel) => area(sel).top), [3, 4, 5, 6, 7], 'what is real, then the title over her rooms, then mornings, then her day, then who it is for');
  assert.equal(area('.tile-ask').top, 9, 'the ask is the last window');
});

test('John 2026-12-23: on a laptop the bedroom art gets a big slot beside its words and the phone (John 2026-12-30), and the desk, hallway and shelf share one row of three equal windows', () => {
  const bedroom = declared('.tile-alarm .tile-body', desk);
  assert.equal(bedroom.display, 'grid');
  const across = tracks(bedroom['grid-template-columns']);
  assert.equal(across.length, 3, 'the words, the phone and the room');
  assert.ok(rem(across.at(-1)) >= 30, 'the art is as wide as a whole column, never squeezed');
  const [top, left, bottom] = declared('.tile-alarm .place', desk)['grid-area'].split('/').map(Number);
  assert.deepEqual([top, left], [1, 3], 'the room is the big slot, from the top');
  assert.ok(bottom === -1 || bottom === tracks(bedroom['grid-template-rows']).length + 1, 'to the bottom');
  const day = declared('.day', desk);
  assert.deepEqual([day.display, day['grid-template-columns'], declared('.day .tile', desk)['grid-column']], ['grid', 'repeat(3,minmax(0,1fr))', 'auto']);
  const row = html.slice(html.indexOf('<div class="day">'), html.indexOf('<article class="tile tile-who'));
  assert.deepEqual([...row.matchAll(/<article class="tile (tile-\w+)/g)].map((m) => m[1]), ['tile-study', 'tile-checkin', 'tile-cheer']);
});
