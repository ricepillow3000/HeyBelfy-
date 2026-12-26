import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared } from './css.mjs';
import { resolve, ratio, lum, faces } from './colour.mjs';
import { boot, node } from './boot.mjs';

const WINDOWS = '.tile, .window:not(dialog)';
const IDLE = '.inactive>.window-bar';
const dimmed = (w) => w.classList.contains('inactive');

test('John 2026-12-22: like Win98, only the window you are in has the full blue bar; the rest fade to a soft lilac bar with dim navy text that still reads', () => {
  assert.equal(declared('.window-bar').background, 'linear-gradient(90deg,var(--glow),var(--glow-to))', 'John 2026-12-23: the active bar keeps its fade, from the deep navy to the cozy edge blue');
  assert.ok(declared(IDLE).background, 'the bars of the windows you are not in have their own faded look');
  const idle = faces(declared(IDLE).background);
  const busy = faces(declared('.window-bar').background);
  assert.equal(idle.length, 2, 'the faded bar is a two stop fade too, like Win98');
  idle.forEach((face, i) => assert.ok(lum(face) > lum(busy[i]) * 3, 'clearly lighter than the active bar at both ends'));
  const text = declared(`${IDLE} .window-name`).color;
  assert.ok(text, 'the name turns dark on the light bar');
  for (const face of idle) assert.ok(ratio(resolve(text), face) >= 4.5, `the name holds 4.5 to 1 on the faded bar, ${ratio(resolve(text), face).toFixed(2)}`);
});

const desk = ({ laptop = true } = {}) => {
  const [notes, bedroom, desk1, welcome] = [node(), node(), node(), node()];
  const run = boot({ motion: laptop, pieces: { '.win-founder': notes, '.welcome': welcome }, lists: { [WINDOWS]: [bedroom, desk1, notes] } });
  const fire = (type, win) => { for (const fn of run.windowEvents[type] ?? []) fn({ target: { closest: (sel) => (sel === '.tile, .window, .welcome' ? win : null) } }); };
  return { notes, bedroom, desk1, welcome, fire };
};

test('on load the one window in front is one you can see: welcome on a laptop, where the notes start closed, and the notes on a phone, which has no welcome window', () => {
  const laptop = desk();
  assert.equal(dimmed(laptop.welcome), false);
  for (const w of [laptop.notes, laptop.bedroom, laptop.desk1]) assert.equal(dimmed(w), true);
  const phone = desk({ laptop: false });
  assert.equal(dimmed(phone.notes), false);
  for (const w of [phone.welcome, phone.bedroom, phone.desk1]) assert.equal(dimmed(w), true);
});

test('a tap on the hero words of a phone never hands the blue bar to a window that is not there', () => {
  const { notes, welcome, fire } = desk({ laptop: false });
  fire('pointerdown', welcome);
  assert.equal(dimmed(notes), false);
  assert.equal(dimmed(welcome), true);
});

for (const type of ['pointerdown', 'focusin']) test(`a ${type} inside another window brings it to the front and fades the last one`, () => {
  const { notes, bedroom, desk1, fire } = desk();
  fire(type, bedroom);
  assert.equal(dimmed(bedroom), false);
  assert.equal(dimmed(notes), true);
  assert.equal(dimmed(desk1), true);
});

test('clicking the desktop, outside every window, keeps the last window in front', () => {
  const { notes, bedroom, fire } = desk();
  fire('pointerdown', bedroom);
  fire('pointerdown', null);
  assert.equal(dimmed(bedroom), false);
  assert.equal(dimmed(notes), true);
});

test('a desktop icon you click or tab to is selected like Win98: a pink label and a darker icon, and its label still reads', () => {
  const picked = declared('.desk-icon:focus span');
  assert.equal(picked.background, 'var(--pink)', 'John 2026-12-23: the picked label is the pink accent');
  assert.ok(ratio(resolve(picked.color), resolve(picked.background)) >= 4.5);
  assert.match(declared('.desk-icon:focus svg').filter ?? '', /^brightness\(0?\.\d+\)$/, 'the art dims a little, like the Win98 selected tint');
});

test('each desktop icon wears the little Win98 shortcut arrow at its bottom left, in logo colours', () => {
  const arrow = declared('.desk-icon::before');
  assert.equal(arrow.content, '""');
  assert.match(arrow.background ?? '', /^url\("data:image\/svg\+xml,.*shape-rendering='crispEdges'/, 'a crisp pixel arrow');
  assert.equal(arrow['pointer-events'], 'none');
  assert.equal(declared('.desk-icon').position, 'relative');
});
