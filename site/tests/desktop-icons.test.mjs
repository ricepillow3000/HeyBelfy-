import { test } from 'node:test';
import assert from 'node:assert/strict';
import { boot } from './boot.mjs';
import { existsSync, readFileSync } from 'node:fs';
import { html } from './source.mjs';
import { declared } from './css.mjs';
import { resolve, ratio, palette } from './colour.mjs';

const nav = html.match(/<nav class="desk-icons"[\s\S]*?<\/nav>/)[0];
const file = (n) => new URL(`../img/desk-${n}.svg`, import.meta.url);
const ICONS = [['room', 'my room'], ['note', 'our notes'], ['updates', 'updates'], ['picture', 'sandworm.jpg'], ['picture', 'nap time.jpg'], ['picture', 'mirror check.jpg'], ['picture', 'mj.jpg'], ['picture', 'where we build.jpg']];

test('John 2026-12-27, "copy exactly how the Windows 98 logos look": the seven desktop icons are real 32px Win98 style pictures, with the same names as before, except the notes one, which says our notes since it opens both', () => {
  assert.deepEqual([...nav.matchAll(/<img src="img\/desk-(\w+)\.svg" width="32" height="32" alt="" draggable="false" decoding="async"><span>([^<]+)<\/span>/g)].map((m) => [m[1], m[2]]), ICONS);
  assert.doesNotMatch(nav, /<svg/, 'the old flat drawings are gone');
  const { width, height } = declared('.desk-icon img');
  assert.deepEqual([width, height, declared('.desk-icons .toy img').width], ['2rem', '2rem', '2rem'], 'one dot of the drawing is one dot on the screen');
});

test('each picture is our own 32 by 32 pixel drawing, crisp, with real Win98 shading', () => {
  for (const n of ['room', 'note', 'updates', 'picture']) {
    assert.ok(existsSync(file(n)), `desk-${n}.svg is there`);
    const art = readFileSync(file(n), 'utf8').replace(/\r\n/g, '\n');
    assert.match(art, /^<svg xmlns="http:\/\/www\.w3\.org\/2000\/svg" viewBox="0 0 32 32" shape-rendering="crispEdges">(?:<path fill="#[0-9A-F]{6}" d="(?:M\d+ \d+h\d+v1h-\d+z)+"\/>)+<\/svg>\n$/);
    const colours = new Set(art.match(/#[0-9A-F]{6}/g));
    assert.ok(colours.size >= 9 && colours.has('#000000') && colours.has('#FFFFFF'), `${n} has ${colours.size} colours`);
  }
});

test('no shortcut arrow, like the icons on Nostalgia: nothing is drawn on top of a desktop icon, not on a link and not on a photo file', () => {
  for (const icon of ['.desk-icon', '.desk-icons .toy', '.toy', '.toy-folder']) for (const spot of ['', ' img', ' span']) for (const layer of ['::before', '::after']) assert.deepEqual(declared(`${icon}${spot}${layer}`), {}, `${icon}${spot}${layer}`);
  for (const icon of ['.desk-icon', '.desk-icon img', '.desk-icons .toy', '.desk-icons .toy img']) assert.doesNotMatch(Object.values(declared(icon)).join(' '), /url\(/, `${icon} has no extra picture`);
});

test('a picked icon gets a navy name with white words and a dotted edge, and a blue tint on its picture', () => {
  for (const pick of ['.desk-icon:is(:focus,.picked)', '.desk-icons .toy:is(:focus,.picked)']) {
    const name = declared(`${pick} span`);
    assert.equal(name.background, '#000080');
    assert.ok(ratio(resolve(name.color), resolve('#000080')) >= 4.5);
    assert.match(name.outline, /^1px dotted /);
    assert.match(declared(`${pick} img`).filter, /#000080/);
  }
});

test('the names are small and still read on the wallpaper in light and dark', () => {
  const name = declared('.desk-icon span');
  assert.equal(name['font-size'], '.75rem');
  for (const mode of ['light', 'dark']) assert.ok(ratio(resolve(name.color, palette(mode)), resolve('var(--desk)', palette(mode))) >= 4.5, mode);
});

test('the notepad cover is pale cyan like the real one, not dark and gritty', () => {
  const dots = (c) => [...(readFileSync(file('note'), 'utf8').match(new RegExp(`fill="${c}" d="([^"]+)"`))?.[1] ?? '').matchAll(/h(\d+)v/g)].reduce((n, m) => n + Number(m[1]), 0);
  const pale = dots('#CCFFFF') + dots('#8FE0E0'), deep = dots('#66CCCC') + dots('#33A3A8');
  assert.ok(pale > deep, `${pale} pale dots, ${deep} deep dots`);
});

test('the dotted edge of a picked name never cuts through the tails of its letters', () => {
  assert.equal(declared('.desk-icon span').padding, '1px 3px');
  assert.equal(declared('.desk-icon').gap, '1px', 'and the name sits where it did');
});

test('the icon you drag passes over the other icons, never behind them', () => {
  assert.equal(declared('.desk-icons .toy.lifted')['z-index'], '1');
});

test('John 2026-12-27, "copy exactly how the Windows 98 logos look": a clicked icon stays navy even while its window is open, and lets go when you click anywhere else', () => {
  const icon = () => { const worn = new Set(); return { worn, classList: { toggle: (name, on) => (on ? worn.add(name) : worn.delete(name)) } }; };
  const [room, note] = [icon(), icon()];
  const env = boot({ lists: { '.desk-icon, .desk-icons .toy': [room, note] } });
  const click = (hit) => env.windowEvents.click.forEach((fn) => fn({ preventDefault() {}, target: { closest: (sel) => (sel === '.desk-icon, .desk-icons .toy' ? hit : null) } }));
  click(note);
  assert.deepEqual([[...room.worn], [...note.worn]], [[], ['picked']]);
  click(room);
  assert.deepEqual([[...room.worn], [...note.worn]], [['picked'], []]);
  click(null);
  assert.deepEqual([[...room.worn], [...note.worn]], [[], []]);
});
