import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared, declaredAt } from './css.mjs';
import { css, outsideMedia, offDesk } from './source.mjs';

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

const belfy = (h) => {
  const [low, off, high] = phone('.hero')['--belfy'].match(/^clamp\(([\d.]+)rem,calc\(var\(--vh,100svh\) - ([\d.]+)rem\),([\d.]+)rem\)$/).slice(1).map((n) => n * 16);
  return Math.min(high, Math.max(low, h - off));
};
const stack = (h) => {
  const lines = { h1: 3, lede: 5 };
  const h1 = len(phone('h1')['font-size']) * 1.02 * lines.h1 + len(third(phone('h1').margin));
  const lede = len(phone('.lede')['font-size']) * 1.4 * lines.lede + len(third(phone('.lede').margin));
  const [above, below] = phone('.stage')['margin-block'].split(' ');
  const stage = len(above) + belfy(h) + len(below);
  const form = len(phone('input')['min-height']) + len(phone('.join-row').gap) + len(phone('.glossy').height);
  return len(phone('.nav')['min-height']) + len(phone('.hero')['padding-block'].split(' ')[0]) + h1 + lede + stage + form;
};

test('on a phone the email field and both join pills sit fully above the taskbar on the first screen, with 16px to spare, at 375x812 and 360x740 (John 2026-12-23: the line under the headline is longer now, so people know what Belfy is in 10 seconds)', () => {
  for (const [w, h] of SCREENS) {
    const used = stack(h);
    assert.ok(used <= h - TASKBAR - 16, `${w}x${h}: ${used}px of headline, line, Belfy and form against ${h - TASKBAR}px of room`);
  }
});

test('John 2026-12-25: the phone hero is one centred grid with one row for Belfy, bigger than before, and her pals on both sides', () => {
  assert.equal(phone('.capsule-line')['font-size'], '.875rem', 'HB-337: the day is a small line under the privacy note, never a bubble over the headline');
  assert.deepEqual([phone('.pals.l')['grid-column'], phone('.pals.r')['grid-column'], phone('.pals')['grid-row']], ['1', '3', '3']);
  assert.equal(phone('.stage')['grid-area'], '3/2', 'Belfy sits in the middle of the row, centred');
  assert.equal(phone('.hero')['grid-template-columns'], 'minmax(0,1fr) auto minmax(0,1fr)');
  assert.ok(len(phone('.hero')['padding-block'].split(' ')[0]) <= 64, 'a short band above the headline');
  assert.deepEqual([740, 812, 844].map(belfy), [152, 168, 168]);
});

test('the start menu is a 2 by 2 sheet on a phone, inset 16px from the curved edge so the bend never clips it, and on a laptop it sits 56px in', () => {
  assert.equal(phone('.start-menu ul')['grid-template-columns'], 'repeat(2,minmax(0,1fr))', 'four tiles, two by two, never four cramped in a row');
  assert.equal(phone('.start-menu').left, '1rem');
  assert.equal(phone('.start-menu').width, 'calc(100vw - 2rem)');
  assert.equal(declared('.start-menu', outsideMedia).left, '3.5rem', 'on a laptop the menu sits well inside the curved edge');
  assert.equal(declared('body', outsideMedia)['padding-bottom'], 'calc(var(--bar) + 1rem)', 'the last text ends 16px above the taskbar');
});

test('nav and taskbar words stay in the flat middle: at least 10 percent in from the sides on a laptop, 6 percent on a phone', () => {
  assert.match(declared('.nav', offDesk).padding, /max\(6vw,calc\(\(100% - var\(--wrap\)\) \/ 2\),1\.25rem\)/, 'nav text keeps 6vw, and the wrap keeps it at 10 percent or more on 1440; John 2026-12-22, replicate nostalgiasoup: the laptop desk has no bar, its wordmark and join sit in the desk corners');
  assert.match(declared('.taskbar', offDesk).padding, /max\(4px,10vw\)/, 'taskbar words 10vw in on a laptop with no desk; John 2026-12-22, "mimic the menu bar bottom left": on the laptop desk the Win98 bar runs edge to edge with start in the corner, like nostalgiasoup');
  assert.match(css, /@media \(orientation:portrait\)\{[^@]*?\.taskbar\{padding-inline:max\(4px,9vw\)\}/, 'and exactly 9vw in on a portrait phone');
});

test('on a phone the notes window leaves room for the cat on top of it', () => {
  assert.ok(len(phone('.win-founder')['margin-top']) >= -len(declared('.cat').top), 'the cat never sits on the window above');
});

test('on a phone the footnote comes before the reserved message slot, so the footnote is on the first screen and the slot is the part below the fold', () => {
  assert.equal(declaredAt('.hero .form-note', 23.4).order, '1');
  assert.equal(declaredAt('.hero .form-note', 90).order, undefined);
});

test('HB-337: the day the phone remembers is one plain 14px Geist Mono line, with no box around it', () => {
  const d = declared('.capsule-line');
  assert.deepEqual([d['font-family'], d['font-size'], d['font-weight']], ['var(--mono)', '.875rem', '500']);
  assert.equal(d.border, undefined, 'no box: it reads as part of the small print');
  assert.equal(d['box-shadow'], undefined);
});

test('the time machine is exactly square at every size', () => {
  for (const rem of [23.4, 48, 56, 63.9, 90]) assert.deepEqual([declaredAt('.time-machine img', rem).width, declaredAt('.time-machine img', rem).height], ['var(--toy)', 'var(--toy)'], `${rem}rem`);
});
