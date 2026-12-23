import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const px = (v) => (v?.endsWith('rem') ? parseFloat(v) * 16 : v?.endsWith('px') ? parseFloat(v) : NaN);

test('the page never scrolls sideways: the main column clips what pokes out', () => {
  assert.equal(declared('main')['overflow-x'], 'clip', 'a scrollbar makes 100vw wider than the page, clip the overflow');
});

test('text colours keep 4.5 to 1 on every zone of the light map and on the ice', () => {
  for (const [zone, ink] of [['--peri', '--ink'], ['--sea', '--ink'], ['--icy', '--ink'], ['--icy', '--deep'], ['--white', '--ink'], ['--edge', '--white'], ['--indigo', '--white']]) {
    assert.ok(ratio(resolve(`var(${ink})`), resolve(`var(${zone})`)) >= 4.5, `${ink} on ${zone}`);
  }
  assert.ok(ratio(resolve(declared('.caption').color), resolve('var(--icy)')) >= 4.5, 'captions read on the ice');
  assert.ok(ratio(resolve(declared('.caption').color), resolve('var(--white)')) >= 4.5, 'and on white');
});

test('the taskbar start and join are pills and the speaker is a Win98 bevel, one join button sits at the right beside the tray, and the menu opens from start', () => {
  const bar = html.match(/<nav class="taskbar"[\s\S]*?<\/nav>/)[0];
  for (const [kind, sel] of [['glossy', 'start'], ['glossy', 'join-now'], ['bevel', 'speaker']]) assert.match(bar, new RegExp(`class="${kind} ${sel}"`), `${sel} wears the ${kind}`);
  assert.ok(bar.indexOf('class="glossy join-now"') < bar.indexOf('class="tray"'), 'join sits next to the tray');
  assert.equal((bar.replace(/<div class="start-menu"[\s\S]*?<\/ul>/, '').replace(/<span class="quick">[\s\S]*?<\/span>/, '').match(/href="#email"/g) || []).length, 1, 'one join button');
  assert.notEqual(declared('.join-now').display, 'none', 'phones get it too');
  assert.ok(px(declared('.bevel')['min-height']) >= 44);
});

test('no lonely last words: the headline and lede balance, the letter lines pretty-wrap', () => {
  assert.equal(declared('h1')['text-wrap'], 'balance');
  assert.equal(declared('h2')['text-wrap'], 'balance');
  assert.equal(declared('p')['text-wrap'], 'pretty');
});

test('an empty status line under a form takes no room', () => {
  const note = declared('.form-note:empty');
  assert.equal(note['min-height'], '0');
  assert.equal(note.margin, '0');
});

test('no word on the page is smaller than 14px, except the 13px mono captions, props labels and pixel labels, and the tiny glyphs inside the window buttons', () => {
  const allowed = new Set(['.window-name', '.caption', '.window-bar i', '.taskbar>.start', '.taskbar>.join-now', '.taskbar .task', '.tray', '.tray-clock']);
  let looked = 0;
  for (const r of rulesIn()) {
    const size = px(r.decls['font-size'] ?? '');
    if (Number.isNaN(size) || r.sels.every((s) => allowed.has(s))) continue;
    looked++;
    assert.ok(size >= 14, `${r.sels.join()} is ${size}px`);
  }
  assert.ok(looked >= 15, `${looked} sizes looked at`);
  for (const sel of ['.window-name', '.caption', '.capsule-line']) {
    for (const rem of [23.4, 48, 90]) assert.ok(px(declaredAt(sel, rem)['font-size']) >= 13, `${sel} is 13px at the least at ${rem}rem`);
  }
  assert.match(css, /\.window-bar i\{[^}]*font-size:\.75rem/);
});
