import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, blocks } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';
import { boot, node } from './boot.mjs';
import { rng, picker } from './random.mjs';
import { table } from '../sound.js';

const bar = html.slice(html.indexOf('<nav class="taskbar"'), html.indexOf('</nav>', html.indexOf('<nav class="taskbar"')));
const menu = bar.match(/<div class="start-menu"[\s\S]*?<\/div>/)[0];
const WINDOWS = ['problem', 'fix', 'who', 'so-far', 'ask', 'notes'];
const NO_TASK = ['welcome', 'hallway'];
const ALL = [...NO_TASK, ...WINDOWS];

test('John 2026-12-27, "make it look exactly like that": the start menu has one plain row with its own little picture for each part of the page, then the notes, each named like the window it opens', () => {
  const tasks = [...menu.matchAll(/<a class="task" href="#([\w-]+)"><img src="img\/menu-([\w-]+)\.svg" width="24" height="24" alt="" decoding="async"><span>(.+?)<\/span><\/a>/g)].map(([, id, art, label]) => [id, art, label.replace(/<\/?u>/g, '')]);
  assert.deepEqual(tasks.map((t) => t[2]), ['the problem', 'the fix', 'so far', 'who it&#39;s for', 'the ask', 'notes']);
  assert.deepEqual(tasks.map((t) => t[0]), ['problem', 'fix', 'so-far', 'who', 'ask', 'notes'], 'each one jumps to its own window');
  assert.deepEqual(tasks.map((t) => t[1]), tasks.map((t) => t[0]), 'with the picture of that window');
  assert.deepEqual(tasks.map((t) => t[0]).sort(), [...WINDOWS].sort(), 'and no window is left out');
  for (const [id, , name] of tasks) assert.ok(html.includes(`<div class="window-bar" id="${id}"><span class="window-name">${name}</span>`), `#${id} is the title bar of the ${name} window`);
});

test('the window buttons sit in the start menu on every screen, never loose on the bar, so a phone keeps a calm bar and still reaches every window', () => {
  const worn = (text) => (text.match(/class="[^"]*\btask\b[^"]*"/g) ?? []).length;
  assert.deepEqual([worn(menu), worn(html)], [6, 6], 'all six in the menu, none anywhere else');
  for (const rem of [20, 23.4, 48, 60, 90]) for (const sel of ['.task', '.task span', '.start-menu .task', '.start-menu a', '.start-menu li', '.start-menu ul']) assert.notEqual(declaredAt(sel, rem).display, 'none', `${sel} shows at ${rem}rem`);
});

test('John 2026-12-27: a window row is flat gray and a full 44px on anything but the laptop desk, 36px there, with the picture and name at the left and the whole name on one line', () => {
  for (const rem of [20, 23.4, 48, 60, 90]) {
    const t = { ...declaredAt('.task', rem), ...declaredAt('.start-menu .task', rem), ...declaredAt('.start-menu a', rem) };
    assert.deepEqual([t.display, t['align-items'], t['min-height'], t.gap, t.padding, t['white-space']], ['flex', 'center', '2.75rem', '6px', '0 1.25rem 0 7px', 'nowrap'], `${rem}rem`);
    for (const k of ['height', 'width', 'justify-content', 'overflow', 'background', 'box-shadow', 'border']) assert.equal(t[k], undefined, `${k} at ${rem}rem`);
  }
  assert.deepEqual(declared('.start-menu a', blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n')), { 'min-height': '2.25rem', 'font-size': '.8125rem' });
  assert.equal(declared('.start-menu').width, undefined, 'the menu grows to fit the longest name, so no name is ever cut');
  for (const r of rulesIn()) assert.ok(!r.sels.some((s) => /\.task::before|\.start-menu a::before/.test(s)), 'its picture is the only one, no notepad beside it');
});

test('John 2026-12-27: the row for the window most in view is bold and nothing else, so it stays flat like the menu he likes', () => {
  const mine = rulesIn().filter((r) => r.sels.some((s) => /\.(?:task|start-menu)\b.*aria-current/.test(s)));
  assert.deepEqual(mine, [{ sels: ['.start-menu a[aria-current=true]'], decls: { 'font-family': 'var(--sans)', 'font-weight': '700' } }]);
  assert.doesNotMatch(menu, /class="[^"]*\bbevel\b/, 'no row wears the raised button look');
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
  const env = boot({ extra, pieces: { ...bars, '.welcome': wins.welcome, '.win-founder': notes }, lists: { '.task': tasks, '.tile, .window:not(.photo)': ['hallway', ...WINDOWS].map((id) => wins[id]) } });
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
