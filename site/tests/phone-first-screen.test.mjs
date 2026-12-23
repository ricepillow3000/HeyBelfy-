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

const HUM = 8 + 39 + 16;

const stack = () => {
  const lines = { h1: 3, lede: 2 };
  const h1 = len(phone('h1')['font-size']) * 1.02 * lines.h1 + len(third(phone('h1').margin));
  const lede = len(phone('.lede')['font-size']) * 1.5 * lines.lede + len(third(phone('.lede').margin));
  const stage = len(phone('.win-logo').width) + 2 * len(phone('.stage').gap ?? declared('.stage').gap) + HUM + len(phone('.stage')['margin-bottom']);
  const form = len(phone('input')['min-height']) + len(phone('.join-row').gap) + len(phone('.glossy').height);
  return len(phone('.nav')['min-height']) + len(phone('.hero')['padding-top']) + h1 + lede + stage + form;
};

test('on a phone the email field and both join pills sit fully above the taskbar on the first screen, with 16px to spare, at 375x812 and 360x740', () => {
  for (const [w, h] of SCREENS) {
    const used = stack();
    assert.ok(used <= h - TASKBAR - 16, `${w}x${h}: ${used}px of headline, line, Belfy and form against ${h - TASKBAR}px of room`);
  }
});

test('the phone hero is one centred grid: the matterhorn and the Nokia flank Belfy on one row, and her mood bubble sits under her, never beside her', () => {
  assert.equal(phone('.capsule-line')['font-size'], '.875rem', 'HB-337: the day is a small line under the privacy note, never a bubble over the headline');
  assert.equal(phone('.capsule').display, 'contents', 'the matterhorn and the Nokia are grid items of the hero');
  assert.equal(phone('.mountain')['grid-area'], '3 / 1', 'the matterhorn takes the left of the row');
  assert.equal(phone('.nokia')['grid-area'], '3 / 3', 'the Nokia takes the mirrored right');
  assert.equal(phone('.stage')['grid-area'], '3 / 2', 'Belfy sits in the middle of the row, centred');
  assert.equal(phone('.hero')['grid-template-columns'], 'minmax(0,1fr) auto minmax(0,1fr)');
  assert.ok(len(phone('.hero')['padding-top']) <= 64, 'a short band above the headline');
  assert.ok(len(phone('.win-logo').width) <= 176, 'Belfy is smaller on a phone');
  assert.equal(phone('.belfy-hum').position, 'absolute', 'the bubble hangs beside the top right of her globe');
  assert.equal(phone('.belfy-hum').left, 'calc(100% + .75rem)', '12px outside the stage, so outside the ring');
  assert.notEqual(declaredAt('.capsule', 60).display, 'none', 'a tablet keeps the props');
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

test('the matterhorn and the phone toy are the same size on one top line on a phone', () => {
  const [m, n] = [declaredAt('.mountain', 23.4), declaredAt('.nokia', 23.4)];
  assert.deepEqual([m.width, m.height, m['align-self'], m['margin-top']], [n.width, n.height, n['align-self'], n['margin-top']]);
  assert.deepEqual([m.width, m['min-width']], ['auto', '2.75rem']);
});

test('on a phone the hum bubble hangs 8px under the tagline and the notes window leaves room for its clippings', () => {
  assert.equal(declaredAt('.belfy-hum', 23.4).top, '-8.25rem');
  assert.equal(declaredAt('.win-founder', 23.4)['margin-top'], '6.25rem');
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

test('from a tablet to 64rem the two buttons are exactly 5rem square, at both ends of the range', () => {
  for (const rem of [48, 56, 63.9]) {
    for (const sel of ['.mountain', '.nokia']) {
      const d = declaredAt(sel, rem);
      assert.deepEqual([d.width, d.height], ['5rem', '5rem'], `${sel} at ${rem}rem`);
    }
  }
});
