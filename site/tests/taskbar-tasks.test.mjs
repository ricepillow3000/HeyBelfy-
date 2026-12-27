import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';
import { boot, node } from './boot.mjs';
import { rng, picker } from './random.mjs';
import { table } from '../sound.js';

const bar = html.slice(html.indexOf('<nav class="taskbar"'), html.indexOf('</nav>', html.indexOf('<nav class="taskbar"')));
const menu = bar.match(/<div class="start-menu"[\s\S]*?<\/div>/)[0];
const WINDOWS = ['problem', 'fix', 'who', 'so-far', 'ask', 'notes'];
const NO_TASK = ['welcome', 'hallway'];
const ALL = [...NO_TASK, ...WINDOWS];

test('John 2026-12-27, "make the bottom bar exactly like this": the start menu has one Win98 button for each step of the pitch, in order, then the notes, each named like the window it opens', () => {
  const tasks = [...menu.matchAll(/<a class="bevel task" href="#([\w-]+)"><span>([^<]+)<\/span><\/a>/g)];
  assert.deepEqual(tasks.map((m) => m[2]), ['the problem', 'the fix', 'who it&#39;s for', 'so far', 'the ask', 'notes']);
  assert.deepEqual(tasks.map((m) => m[1]), WINDOWS, 'each one jumps to its own window');
  for (const [, id, name] of tasks) assert.ok(html.includes(`<div class="window-bar" id="${id}"><span class="window-name">${name}</span>`), `#${id} is the title bar of the ${name} window`);
});

test('the window buttons sit in the start menu on every screen, never loose on the bar, so a phone keeps a calm bar and still reaches every window', () => {
  assert.equal(bar.split('class="bevel task"').length - 1, menu.split('class="bevel task"').length - 1, 'none outside the menu');
  for (const rem of [20, 23.4, 48, 60, 90]) for (const sel of ['.task', '.task span', '.start-menu .task', '.start-menu a', '.start-menu li', '.start-menu ul']) assert.notEqual(declaredAt(sel, rem).display, 'none', `${sel} shows at ${rem}rem`);
});

test('a window button is a 44px Win98 bevel with the notepad icon, and a long name ends in dots like Win98', () => {
  for (const rem of [20, 23.4, 60, 90]) {
    const t = { ...declaredAt('.bevel', rem), ...declaredAt('.task', rem), ...declaredAt('.start-menu a', rem) };
    assert.ok(parseFloat(t['min-height']) >= 2.75, `never under 44px tall at ${rem}rem`);
    assert.equal(t.height, undefined, 'nothing pins it shorter');
    assert.equal(t.width, '100%', 'and it is as wide as its place in the menu');
  }
  for (const rem of [48, 60, 90]) assert.equal(declaredAt('.start-menu a', rem)['justify-content'], 'flex-start', 'icon and name sit at the left');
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

const tasksBoot = (extra) => {
  const wins = Object.fromEntries(ALL.map((id) => [id, node({ id })]));
  const inside = Object.fromEntries(ALL.map((id) => [id, { closest: (sel) => (sel === '.tile, .window, .welcome' ? wins[id] : null) }]));
  const bars = Object.fromEntries(WINDOWS.map((id) => [`#${id}`, node({ parentElement: wins[id] })]));
  const tasks = WINDOWS.map((id) => {
    const attrs = {};
    return node({ hash: `#${id}`, attrs, setAttribute(k, v) { attrs[k] = v; } });
  });
  const notes = Object.assign(wins.notes, { classList: node().classList });
  notes.classList.add('open');
  const env = boot({ extra, pieces: { ...bars, '.welcome': wins.welcome, '.win-founder': notes }, lists: { '.task': tasks, '.tile, .window:not(dialog)': ['hallway', ...WINDOWS].map((id) => wins[id]) } });
  const watcher = env.observers.find((o) => o.watching.has(wins.problem));
  const see = (sizes) => watcher.fn(Object.entries(sizes).filter(([id]) => watcher.watching.has(wins[id])).map(([id, [w, h]]) => ({ target: wins[id], isIntersecting: w * h > 0, intersectionRect: { width: w, height: h } })));
  const pressed = () => tasks.filter((t) => t.attrs['aria-current'] === 'true').map((t) => t.hash);
  const focus = (target) => { for (const fn of env.windowEvents.focusin) fn({ target }); };
  return { env, watcher, wins, inside, tasks, see, pressed, focus };
};

test('one observer watches every window, with fine steps, and nothing listens to scroll', () => {
  const t = tasksBoot();
  assert.ok(t.watcher, 'the windows are watched');
  for (const id of WINDOWS) assert.ok(t.watcher.watching.has(t.wins[id]), `the ${id} window is watched`);
  assert.ok(t.watcher.options?.threshold?.length >= 10, 'it hears small changes, not only in and out');
  assert.equal(t.env.windowEvents.scroll, undefined);
});

test('the pressed task follows the window that fills the most of the screen, and moves when you scroll', () => {
  const t = tasksBoot();
  assert.deepEqual(t.pressed(), [], 'the welcome window is in front at the top, and it has no task');
  t.see({ welcome: [500, 500], problem: [600, 500], notes: [500, 200] });
  assert.deepEqual(t.pressed(), [], 'and it stays in front while it is on screen');
  t.see({ welcome: [0, 0], problem: [600, 500], notes: [500, 200] });
  assert.deepEqual(t.pressed(), ['#problem']);
  assert.equal(t.tasks[5].attrs['aria-current'], 'false', 'the others are not current');
  t.see({ problem: [600, 100], fix: [300, 400], notes: [500, 300] });
  assert.deepEqual(t.pressed(), ['#notes'], 'the biggest one on screen wins, side columns too');
  t.see({ problem: [0, 0], fix: [0, 0], notes: [0, 0] });
  assert.deepEqual(t.pressed(), [], 'with none of them on screen, no window is current');
});

test('pressing a task presses that task at once, even with a bigger window beside it, and it stays pressed until it scrolls away, like the Win98 active window', () => {
  const t = tasksBoot();
  t.see({ welcome: [0, 0], problem: [600, 100], notes: [500, 600] });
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

test('John 2026-12-23: a window with no button in the menu, like the hallway, comes to the front when you click it and lets go once you scroll it away, so the menu never gets stuck', () => {
  const t = tasksBoot();
  t.focus(t.inside.hallway);
  assert.deepEqual(t.pressed(), [], 'the hallway is in front, and no button claims it');
  t.see({ hallway: [500, 100], who: [600, 500] });
  assert.deepEqual(t.pressed(), [], 'it stays in front while you can see it, even beside a bigger window');
  t.see({ hallway: [0, 0], who: [600, 500] });
  assert.deepEqual(t.pressed(), ['#who']);
});

test('on a phone the menu tells the truth too: nothing is pressed at the top of the page, even when the first window peeks in, and then only a window you opened, until it scrolls away', () => {
  const t = tasksBoot({ matchMedia: (query) => ({ matches: !query.includes('min-width'), addEventListener() {} }) });
  assert.deepEqual(t.pressed(), [], 'you just arrived, so no window is current yet');
  t.see({ welcome: [0, 0], problem: [375, 40] });
  assert.deepEqual(t.pressed(), [], 'the hero has no box of its own on a phone, and a peek at the next window does not make it current');
  t.focus(t.inside.fix);
  t.see({ problem: [375, 200], fix: [375, 300] });
  assert.deepEqual(t.pressed(), ['#fix']);
  t.see({ fix: [0, 0], problem: [0, 0] });
  assert.deepEqual(t.pressed(), []);
});

test('property: whatever you scroll to or click, the only pressed button is the one of the window in front: the one you clicked while you can see it, or else the biggest on screen', () => {
  for (let seed = 1; seed <= 200; seed++) {
    const random = rng(seed);
    const pick = picker(random);
    const t = tasksBoot();
    const area = {};
    let clicked = 'welcome';
    for (let i = 0; i < 12; i++) {
      if (random() < 0.5) {
        const sizes = Object.fromEntries(ALL.filter(() => random() < 0.6).map((id) => [id, random() < 0.4 ? [0, 0] : [500, Math.ceil(random() * 600)]]));
        t.see(sizes);
        for (const [id, [w, h]] of Object.entries(sizes)) area[id] = w * h;
        if (clicked in sizes && !area[clicked]) clicked = null;
      } else {
        clicked = pick(ALL);
        t.focus(t.inside[clicked]);
      }
      const most = Math.max(0, ...Object.values(area));
      const front = clicked ? [clicked] : most ? ALL.filter((id) => area[id] === most) : ['welcome'];
      const allowed = front.map((id) => (WINDOWS.includes(id) ? [`#${id}`] : []));
      assert.ok(allowed.some((want) => want.join() === t.pressed().join()), `seed ${seed} step ${i}: ${t.pressed().join() || 'nothing'} is pressed, ${front.join(' or ')} is in front`);
    }
  }
});
