import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared, declaredAt } from './css.mjs';
import { html, css, outsideMedia, offDesk } from './source.mjs';

const root = declaredAt(':root', 23.4);
const len = (v) => {
  const t = (v ?? '').trim();
  const sum = t.match(/^calc\((.+) \+ (.+)\)$/);
  if (sum) return len(sum[1]) + len(sum[2]);
  if (t.startsWith('var(')) return len(root[t.match(/var\((--[\w-]+)\)/)[1]]);
  return t.endsWith('rem') ? parseFloat(t) * 16 : t.endsWith('px') ? parseFloat(t) : NaN;
};
const phone = (sel) => declaredAt(sel, 23.4);
const third = (margin) => margin.split(/\s+/).at(-1);

const SCREENS = [[375, 812], [360, 740]];
const TASKBAR = len(declared('.taskbar').height);

const [, wide, tall] = html.match(/<img src="img\/join-round\.svg" width="(\d+)" height="(\d+)"/);

const stack = () => {
  const lines = { h1: 3, lede: 5 };
  const h1 = len(phone('h1')['font-size']) * 1.02 * lines.h1 + len(third(phone('h1').margin));
  const lede = len(phone('.lede')['font-size']) * 1.4 * lines.lede + len(third(phone('.lede').margin));
  const [above, below] = phone('.stage')['margin-block'].split(' ');
  const stage = len(above) + len(phone('.win-logo').width) + len(below);
  const form = len(phone('input')['min-height']) + len(phone('.join-row').gap) + len(phone('.join-row .drawn').width) * tall / wide;
  return len(phone('.nav')['min-height']) + len(phone('.hero')['padding-top']) + h1 + lede + stage + form;
};

test('on a phone the email field and his join button sit fully above the taskbar on the first screen, with 16px to spare, at 375x812 and 360x740 (John 2026-12-23: the line under the headline is longer now, so people know what Belfy is in 10 seconds)', () => {
  for (const [w, h] of SCREENS) {
    const used = stack();
    assert.ok(used <= h - TASKBAR - 16, `${w}x${h}: ${used}px of headline, line, Belfy and form against ${h - TASKBAR}px of room`);
  }
});

test('John 2026-12-27: fewer words, more picture: on a tall phone the room photo takes the 64px the shorter words gave back, and Belfy stays the same size', () => {
  const tall = css.match(/:where\(\[data-phone=tall\]\) \.stage\{margin-block:([^}]+)\}/)?.[1] ?? '';
  const room = (margin) => margin.split(' ').reduce((sum, v) => sum + len(v), 0);
  assert.equal(room(tall) - room(phone('.stage')['margin-block']), 64);
});

test('John 2026-12-23: the phone hero is one centred grid with the room photo behind one row: the time machine, and Belfy in the middle', () => {
  assert.equal(phone('.capsule-line')['font-size'], '.875rem', 'HB-337: the day is a small line under the privacy note, never a bubble over the headline');
  assert.equal(phone('.capsule').display, 'contents', 'the time machine is a grid item of the hero');
  assert.equal(phone('.time-machine')['grid-area'], '3 / 1', 'the time machine takes the left of the row');
  assert.equal(phone('.welcome-page::before')['grid-row'], '3', 'the room is behind that same row');
  assert.equal(phone('.stage')['grid-area'], '3 / 2', 'Belfy sits in the middle of the row, centred');
  assert.equal(phone('.hero')['grid-template-columns'], 'minmax(0,1fr) auto minmax(0,1fr)');
  assert.ok(len(phone('.hero')['padding-top']) <= 64, 'a short band above the headline');
  assert.ok(len(phone('.win-logo').width) <= 176, 'Belfy is smaller on a phone');
  assert.notEqual(declaredAt('.capsule', 60).display, 'none', 'a tablet keeps the time machine');
});

test('John 2026-12-27, glued to the left on top of the bar like his favorite page: on a phone and a tablet the start menu is one column of rows in the left corner, 200px wide, so it fits the smallest phone', () => {
  for (const rem of [20, 23.4, 48, 60]) {
    const [box, list] = [declaredAt('.start-menu', rem), declaredAt('.start-menu ul', rem)];
    assert.deepEqual([box.position, box.left, box.right, box.width, box['min-width']], ['fixed', '0', undefined, undefined, '12.5rem'], `${rem}rem`);
    assert.deepEqual([list.display, list['grid-template-columns'], list.columns], [undefined, undefined, undefined], `one column at ${rem}rem`);
  }
  assert.equal(declared('body', outsideMedia)['padding-bottom'], 'calc(var(--bar) + 1rem)', 'the last text ends 16px above the taskbar');
});

test('nav words stay in the flat middle: at least 10 percent in from the sides on a laptop, 6 percent on a phone; John 2026-12-27, "make the bottom bar exactly like this": the bar runs edge to edge with start in the corner, clear of a notch on either side', () => {
  assert.match(declared('.nav', offDesk).padding, /max\(6vw,calc\(\(100% - var\(--wrap\)\) \/ 2\),1\.25rem\)/, 'nav text keeps 6vw, and the wrap keeps it at 10 percent or more on 1440; John 2026-12-22, replicate nostalgiasoup: the laptop desk has no bar, its wordmark and join sit in the desk corners');
  for (const rem of [20, 23.4, 60, 90]) assert.equal(declaredAt('.taskbar', rem).padding, '0 max(2px,env(safe-area-inset-right)) 0 max(2px,env(safe-area-inset-left))', `${rem}rem`);
  assert.doesNotMatch(css, /\.taskbar\{padding-inline/, 'and no turned phone pushes it in');
});

test('on a phone the notes window leaves room for the cat on top of it', () => {
  assert.ok(len(phone('.win-founder')['margin-top']) >= -len(declared('.cat').top), 'the cat never sits on the window above');
});

test('on a phone the footnote comes before the reserved message slot, so the footnote is on the first screen and the slot is the part below the fold', () => {
  assert.equal(declaredAt('.hero .form-note', 23.4).order, '1');
  assert.equal(declaredAt('.hero .form-note', 90).order, undefined);
});

test('HB-337: the day the phone remembers is one plain 14px line in the same Arial as the page (John 2026-12-27, "replace the current font", only normal and bold), with no box around it', () => {
  const d = declared('.capsule-line');
  assert.deepEqual([d['font-family'], d['font-size'], d['font-weight']], [undefined, '.875rem', '400']);
  assert.equal(declared('body')['font-family'], 'var(--sans)');
  assert.equal(d.border, undefined, 'no box: it reads as part of the small print');
  assert.equal(d['box-shadow'], undefined);
});

test('from a tablet to 64rem the time machine is exactly 5rem square, at both ends of the range', () => {
  for (const rem of [48, 56, 63.9]) assert.deepEqual([declaredAt('.time-machine', rem).width, declaredAt('.time-machine', rem).height], ['5rem', '5rem'], `${rem}rem`);
});
