import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared } from './css.mjs';
import { resolve, ratio } from './colour.mjs';
import { boot, node } from './boot.mjs';

const WINDOWS = '.tile, .window:not(dialog)';

const desk = ({ laptop = true } = {}) => {
  const named = { notes: node(), bedroom: node(), desk1: node(), welcome: node() };
  const { notes, bedroom, desk1, welcome } = named;
  const tasks = Object.keys(named).map((name) => {
    const attrs = {};
    return node({ hash: `#${name}`, name, attrs, setAttribute(k, v) { attrs[k] = v; } });
  });
  const bars = Object.fromEntries(Object.entries(named).map(([name, win]) => [`#${name}`, node({ parentElement: win })]));
  const run = boot({ motion: laptop, pieces: { ...bars, '.win-founder': notes, '.welcome': welcome }, lists: { [WINDOWS]: [bedroom, desk1, notes], '.task': tasks } });
  const front = () => {
    for (const t of tasks) assert.match(t.attrs['aria-current'], /^(true|false)$/, `${t.name} says if it is the one in front`);
    return tasks.filter((t) => t.attrs['aria-current'] === 'true').map((t) => t.name);
  };
  const fire = (type, win) => { for (const fn of run.windowEvents[type] ?? []) fn({ target: { closest: (sel) => (sel === '.tile, .window, .welcome' ? win : null) } }); };
  return { ...named, front, fire };
};

test('on load the one window in front is one you can see: welcome on a laptop, where the notes start closed, and none on a phone, where nothing is picked yet', () => {
  assert.deepEqual(desk().front(), ['welcome']);
  assert.deepEqual(desk({ laptop: false }).front(), []);
});

test('a tap on the hero words of a phone never puts a window in front that is not there', () => {
  const { welcome, front, fire } = desk({ laptop: false });
  fire('pointerdown', welcome);
  assert.deepEqual(front(), []);
});

for (const type of ['pointerdown', 'focusin']) test(`a ${type} inside another window brings it to the front, so its line in the start menu is the only pressed one`, () => {
  const { bedroom, desk1, front, fire } = desk();
  fire(type, bedroom);
  assert.deepEqual(front(), ['bedroom']);
  fire(type, desk1);
  assert.deepEqual(front(), ['desk1']);
});

test('clicking the desktop, outside every window, keeps the last window in front', () => {
  const { bedroom, front, fire } = desk();
  fire('pointerdown', bedroom);
  fire('pointerdown', null);
  assert.deepEqual(front(), ['bedroom']);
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
