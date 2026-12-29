import { test } from 'node:test';
import assert from 'node:assert/strict';
import { declared } from './css.mjs';
import { resolve, ratio } from './colour.mjs';
import { boot, node } from './boot.mjs';

const WINDOWS = '.tile, .window:not(.photo)';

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

test('a desktop icon you click or tab to is selected like Win98 (John 2026-12-27: picked ones turn navy): white words on a navy label with a dotted edge, a navy tint on the picture, and no pink', () => {
  for (const icon of ['.desk-icon', '.desk-icons .toy']) {
    const picked = declared(`${icon}:is(:focus,.picked) span`);
    assert.deepEqual([picked.background, picked.color, picked['text-shadow'], picked.outline], ['#000080', '#FFFFFF', 'none', '1px dotted #fff'], `${icon} label`);
    assert.ok(ratio(resolve(picked.color), resolve(picked.background)) >= 4.5);
    assert.equal(declared(`${icon}:is(:focus,.picked) img`).filter, 'opacity(.5) drop-shadow(0 0 0 #000080) drop-shadow(0 0 0 #000080)', `${icon} picture`);
  }
});
