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

test('John 2026-12-27, glued to the left on top of the bar like his favorite page: on a phone and a tablet the start menu is one column of rows in the left corner, 200px wide, so it fits the smallest phone', () => {
  for (const rem of [20, 23.4, 48, 60]) {
    const [box, list] = [declaredAt('.start-menu', rem), declaredAt('.start-menu ul', rem)];
    assert.deepEqual([box.position, box.left, box.right, box.width, box['min-width']], ['fixed', '0', undefined, undefined, '12.5rem'], `${rem}rem`);
    assert.deepEqual([list.display, list['grid-template-columns'], list.columns], [undefined, undefined, undefined], `one column at ${rem}rem`);
  }
  assert.equal(declared('body', outsideMedia)['padding-bottom'], 'calc(var(--bar) + 1rem)', 'the last text ends 16px above the taskbar');
});

test('nav words stay in the flat middle: at least 10 percent in from the sides on a laptop, 6 percent on a phone; John 2026-12-27, "make the bottom bar exactly like this": the bar runs edge to edge with start in the corner, clear of a notch on either side', () => {
  assert.match(declared('.nav', offDesk).padding, /max\(\.75rem,calc\(\(100% - var\(--wrap\)\) \/ 2\)\)/, 'the logo lines up with the window under it, and the wrap keeps it at 10 percent or more on 1440; John 2026-12-22, replicate nostalgiasoup: the laptop desk has no bar, its wordmark and join sit in the desk corners');
  for (const rem of [20, 23.4, 60, 90]) assert.equal(declaredAt('.taskbar', rem).padding, '0 max(2px,env(safe-area-inset-right)) 0 max(2px,env(safe-area-inset-left))', `${rem}rem`);
  assert.doesNotMatch(css, /\.taskbar\{padding-inline/, 'and no turned phone pushes it in');
});

test('on a phone the notes window leaves room for the cat on top of it', () => {
  assert.ok(len(phone('.win-founder')['margin-top']) >= -len(declared('.cat').top), 'the cat never sits on the window above');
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
