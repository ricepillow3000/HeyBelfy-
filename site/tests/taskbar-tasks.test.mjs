import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, blocks, outsideMedia } from './source.mjs';
import { declared, rulesIn } from './css.mjs';
import { boot, node } from './boot.mjs';
import { rng, picker } from './random.mjs';
import { table } from '../sound.js';

const DESK = '@media (min-width:80rem) and (min-height:35rem)';
const desk = blocks(css, DESK).join('\n');
const elsewhere = blocks(css, '@media').filter((b) => !desk.includes(b)).join('\n');
const bar = html.slice(html.indexOf('<nav class="taskbar"'), html.indexOf('</nav>', html.indexOf('<nav class="taskbar"')));
const WINDOWS = ['problem', 'fix', 'who', 'so-far', 'ask', 'notes'];
const NO_TASK = ['hallway'];
const ALL = [...NO_TASK, ...WINDOWS];

test('John 2026-12-23: the taskbar has one Win98 task button for each step of the pitch, in order, then the notes, after the join pill and before the tray', () => {
  const tasks = [...bar.matchAll(/<a class="bevel task" href="#([\w-]+)"><span>([^<]+)<\/span><\/a>/g)];
  assert.deepEqual(tasks.map((m) => m[2]), ['the problem', 'the fix', 'who it&#39;s for', 'so far', 'the ask', 'notes']);
  assert.deepEqual(tasks.map((m) => m[1]), WINDOWS, 'each one jumps to its own window');
  assert.ok(bar.indexOf('class="glossy join-now"') < bar.indexOf('class="bevel task"'), 'the tasks come after the join pill');
  assert.ok(bar.lastIndexOf('class="bevel task"') < bar.indexOf('class="tray"'), 'and before the tray');
  for (const [, id, name] of tasks) assert.ok(html.includes(`<div class="window-bar" id="${id}"><span class="window-name">${name}</span>`), `#${id} is the title bar of the ${name} window`);
});

test('the task buttons only show on a laptop, so phones keep the taskbar they have today', () => {
  assert.equal(declared('.task', outsideMedia).display, 'none');
  assert.equal(declared('.task', elsewhere).display, undefined, 'no other screen size shows them');
  assert.notEqual(declared('.taskbar .task', desk).display ?? 'none', 'none', 'a laptop shows them');
});

test('a task button is a 44px Win98 bevel with the notepad icon, and a long name ends in dots like Win98', () => {
  const t = declared('.taskbar .task', desk);
  assert.ok(parseFloat(t['min-width']) >= 2.75, 'never squeezed under 44px');
  assert.match(t.flex, /^0 1 [\d.]+rem$/, 'it never grows past a set width, like Win98, and only shrinks when the bar is full');
  assert.equal(t['justify-content'], 'flex-start', 'icon and name sit at the left');
  assert.equal(declared('.task::before').background, declared('.window-bar::before').background, 'the same notepad icon as the title bars');
  const name = declared('.task span');
  assert.equal(name.overflow, 'hidden');
  assert.equal(name['text-overflow'], 'ellipsis');
  assert.equal(name['white-space'], 'nowrap');
});

test('the task for the window most in view looks pressed in, with the same sunk bevel as every pressed button', () => {
  const sunk = rulesIn().find((r) => r.sels.includes('.bevel[aria-pressed=true]'));
  assert.ok(sunk.sels.includes('.bevel[aria-current=true]'), 'the current task shares the pressed look');
});

test('pressing a task button plays the window button click', () => {
  assert.deepEqual(table.find(([, sel]) => sel === '.task'), ['click', '.task', 'winbtn']);
  assert.ok(table.findIndex(([, sel]) => sel === '.task') < table.findIndex(([, sel]) => sel.startsWith('a[href]')), 'before the plain link tap, so it wins');
});

const tasksBoot = () => {
  const wins = Object.fromEntries(ALL.map((id) => [id, node({ id })]));
  const inside = Object.fromEntries(ALL.map((id) => [id, { closest: (sel) => (sel === '.tile, .window' ? wins[id] : null) }]));
  const bars = Object.fromEntries(WINDOWS.map((id) => [`#${id}`, node({ parentElement: wins[id] })]));
  const tasks = WINDOWS.map((id) => {
    const attrs = {};
    return node({ hash: `#${id}`, attrs, setAttribute(k, v) { attrs[k] = v; } });
  });
  const notes = Object.assign(wins.notes, { classList: node().classList });
  notes.classList.add('open');
  const env = boot({ pieces: { ...bars, '.win-founder': notes }, lists: { '.task': tasks, '.tile, .window:not(dialog)': ['hallway', ...WINDOWS].map((id) => wins[id]) } });
  const watcher = env.observers.find((o) => o.watching.has(wins.problem));
  const see = (sizes) => watcher.fn(Object.entries(sizes).filter(([id]) => watcher.watching.has(wins[id])).map(([id, [w, h]]) => ({ target: wins[id], isIntersecting: w * h > 0, intersectionRect: { width: w, height: h } })));
  const pressed = () => tasks.filter((t) => t.attrs['aria-current'] === 'true').map((t) => t.hash);
  const focus = (target) => { for (const fn of env.windowEvents.focusin) fn({ target }); };
  const lit = () => Object.keys(wins).filter((id) => !wins[id].classList.contains('inactive'));
  return { env, watcher, wins, inside, tasks, see, pressed, focus, lit };
};

test('one observer watches every window, with fine steps, and nothing listens to scroll', () => {
  const t = tasksBoot();
  assert.ok(t.watcher, 'the windows are watched');
  for (const id of WINDOWS) assert.ok(t.watcher.watching.has(t.wins[id]), `the ${id} window is watched`);
  assert.ok(t.watcher.options?.threshold?.length >= 10, 'it hears small changes, not only in and out');
  assert.equal(t.env.windowEvents.scroll, undefined);
  assert.equal(t.watcher.options.rootMargin, '0px 0px -10% 0px', 'John 2026-12-25: a window that only peeks out under the open desk is not in front yet');
});

test('John 2026-12-25: the open desk at the top is no window, so no task is pressed there; then the pressed task follows the window that fills the most of the screen, and moves when you scroll', () => {
  const t = tasksBoot();
  assert.deepEqual([t.lit(), t.pressed()], [[], []], 'nothing is in front of the open desk');
  t.see({ problem: [600, 500], notes: [500, 200] });
  assert.deepEqual(t.pressed(), ['#problem']);
  assert.equal(t.tasks[5].attrs['aria-current'], 'false', 'the others are not current');
  t.see({ problem: [600, 100], fix: [300, 400], notes: [500, 300] });
  assert.deepEqual(t.pressed(), ['#notes'], 'the biggest one on screen wins, side columns too');
  t.see({ problem: [0, 0], fix: [0, 0], notes: [0, 0] });
  assert.deepEqual(t.pressed(), [], 'with none of them on screen, no window is current');
});

test('a window that has only just touched the screen, with no pixel of it counted yet, already gets the blue bar, because the browser may not call again until much more of it shows', () => {
  const t = tasksBoot();
  t.watcher.fn([{ target: t.wins.problem, isIntersecting: true, intersectionRect: { width: 600, height: 0 } }]);
  assert.deepEqual([t.lit(), t.pressed()], [['problem'], ['#problem']]);
  t.see({ problem: [0, 0] });
  assert.deepEqual(t.lit(), []);
});

test('pressing a task presses that task at once, even with a bigger window beside it, and it stays pressed until it scrolls away, like the Win98 active window', () => {
  const t = tasksBoot();
  t.see({ problem: [600, 100], notes: [500, 600] });
  assert.deepEqual(t.pressed(), ['#notes']);
  t.focus({ closest: () => null });
  assert.deepEqual(t.pressed(), ['#notes'], 'focus on the taskbar itself changes nothing');
  t.focus(t.inside.fix);
  assert.deepEqual(t.pressed(), ['#fix'], 'the jump puts focus in the fix window, so the fix is the active one');
  t.see({ fix: [300, 300], notes: [500, 700] });
  assert.deepEqual(t.pressed(), ['#fix'], 'the tall notes window beside it does not steal it');
  t.see({ fix: [0, 0], notes: [500, 700] });
  assert.deepEqual(t.pressed(), ['#notes'], 'once the fix scrolls away, the biggest one on screen takes over again');
});

test('John 2026-12-23: a window with no task button, like the hallway, comes to the front when you click it and lets go once you scroll it away, so the taskbar never gets stuck', () => {
  const t = tasksBoot();
  t.focus(t.inside.hallway);
  assert.deepEqual([t.lit(), t.pressed()], [['hallway'], []], 'the hallway is in front, and no task claims it');
  t.see({ hallway: [500, 400], who: [600, 100] });
  assert.deepEqual([t.lit(), t.pressed()], [['hallway'], []], 'it stays in front while you can see it');
  t.see({ hallway: [0, 0], who: [600, 500] });
  assert.deepEqual([t.lit(), t.pressed()], [['who'], ['#who']]);
});

test('property: whatever you scroll to or click, one window has the blue bar while any is on screen, never two, and the only pressed task is its own', () => {
  for (let seed = 1; seed <= 200; seed++) {
    const random = rng(seed);
    const pick = picker(random);
    const t = tasksBoot();
    const shown = {};
    for (let i = 0; i < 12; i++) {
      const look = random() < 0.5;
      const sizes = look ? Object.fromEntries(ALL.filter(() => random() < 0.6).map((id) => [id, random() < 0.4 ? [0, 0] : [500, Math.ceil(random() * 600)]])) : {};
      if (look) t.see(Object.assign(shown, sizes) && sizes);
      else t.focus(t.inside[pick(ALL)]);
      const lit = t.lit();
      assert.ok(lit.length <= 1, `seed ${seed} step ${i}`);
      if (!look || Object.values(shown).some(([w, h]) => w * h > 0)) assert.equal(lit.length, 1, `seed ${seed} step ${i}`);
      assert.deepEqual(t.pressed(), WINDOWS.includes(lit[0]) ? [`#${lit[0]}`] : [], `seed ${seed} step ${i}`);
    }
  }
});
