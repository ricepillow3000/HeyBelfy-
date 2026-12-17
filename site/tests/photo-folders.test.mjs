import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { html, js } from './source.mjs';
import { declaredAt } from './css.mjs';

const hero = html.slice(html.indexOf('<section class="hero"'), html.indexOf('<section class="meet"'));
const FOLDERS = [
  { name: 'lab', title: 'lab day.jpg', file: 'lab-day', alt: 'john at the lab', size: [360, 458] },
  { name: 'nap', title: 'nap time.jpg', file: 'nap-time', alt: 'my teammate napping', size: [314, 480] },
  { name: 'mirror', title: 'mirror check.jpg', file: 'mirror-check', alt: "john's mirror selfie", size: [480, 405] },
  { name: 'meetup', title: 'meetup.jpg', file: 'meetup', alt: 'john talking with people at an event', size: [407, 480] },
];

test('HB-88: the desk has four pixel folders, each a real button that says which photo it opens', () => {
  assert.equal([...hero.matchAll(/class="toy toy-folder /g)].length, 4, 'four folders on the hero desk');
  for (const f of FOLDERS) {
    const open = hero.match(new RegExp(`<button type="button" class="toy toy-folder toy-${f.name}" ([^>]*)><svg ([^>]*)>`));
    assert.ok(open, `the ${f.name} folder is a button`);
    assert.match(open[1], new RegExp(`aria-label="Folder: ${f.title}, tap to open"`));
    assert.match(open[1], new RegExp(`aria-controls="photo-${f.name}"`));
    assert.match(open[1], /aria-haspopup="dialog"/);
    assert.match(open[2], /aria-hidden="true"/, 'the art hides from screen readers, the button speaks');
    assert.doesNotMatch(open[2], /role=|aria-label/);
  }
});

test('HB-88: the four folders are drawn the same way in four colours, hand-made rects only', () => {
  const art = FOLDERS.map((f) => hero.match(new RegExp(`toy-${f.name}"[^>]*><svg [^>]*>([\\s\\S]*?)</svg>`))[1]);
  for (const a of art) assert.equal(a.replace(/<rect [^>]*\/>/g, ''), '', 'only rect pixels');
  const fills = art.map((a) => [...new Set([...a.matchAll(/fill="(#[0-9A-F]{6})"/g)].map((m) => m[1]))].sort().join());
  assert.equal(new Set(fills).size, 4, 'each folder has its own colour');
});

test('HB-88: each folder has a window with a title bar, its photo and a close button, kept out of the hero', () => {
  assert.doesNotMatch(hero, /<dialog/, 'the windows are not part of the desk');
  for (const f of FOLDERS) {
    const win = html.match(new RegExp(`<dialog class="window photo" id="photo-${f.name}" aria-labelledby="photo-${f.name}-name">([\\s\\S]*?)</dialog>`));
    assert.ok(win, `the ${f.name} window is a native dialog`);
    assert.match(win[1], new RegExp(`<span class="window-name" id="photo-${f.name}-name">${f.title}</span>`));
    assert.match(win[1], /<button class="bevel" type="button" aria-label="Close [^"]*">×<\/button>/);
    const img = win[1].match(/<img ([^>]*)>/)[1];
    assert.match(img, new RegExp(`src="img/${f.file}\\.webp"`));
    assert.match(img, new RegExp(`width="${f.size[0]}" height="${f.size[1]}"`));
    assert.match(img, /decoding="async"/);
    assert.match(img, /loading="lazy"/);
    assert.match(img, new RegExp(`alt="${f.alt}"`));
    assert.ok(existsSync(new URL(`../img/${f.file}.webp`, import.meta.url)), `${f.file}.webp is on the site`);
  }
});

test('HB-88: the four folders stand on either side of the desk on a laptop and beside Belfy on tablets', () => {
  assert.equal(declaredAt('.toy', 70).display, 'none', 'the other toys stay hidden on tablets');
  assert.equal(declaredAt('.toy-folder', 70).display, 'block', 'the folders show on tablets');
  for (const f of FOLDERS) assert.ok(declaredAt(`.toy-${f.name}`, 70).left, `the ${f.name} folder has its own spot beside Belfy`);
  assert.equal(declaredAt('.toy', 90).display, 'block');
  assert.ok(declaredAt('.toy-lab', 90).left, 'the lab folder stands on the left');
  assert.ok(declaredAt('.toy-nap', 90).right, 'the nap folder stands on the right');
  assert.ok(declaredAt('.toy-mirror', 90).left, 'the mirror folder stands on the left');
  assert.ok(declaredAt('.toy-meetup', 90).right, 'the meetup folder stands on the right');
  assert.equal(declaredAt('.toy-nap', 90).bottom, '10rem', 'high enough to clear the opened time capsule note above the Nokia');
  assert.equal(declaredAt('.toy-folder', 90)['--hy'], '6px');
});

test('HB-88: the open window is a centred win98 window inside the screen, never wider or taller than it', () => {
  const win = declaredAt('dialog.photo', 90);
  assert.equal(win.position, 'fixed');
  assert.equal(win.margin, 'auto');
  assert.match(win['max-width'], /100vw/);
  assert.match(declaredAt('.photo img', 90)['max-height'], /100svh/);
  assert.equal(declaredAt('.photo img', 23.4)['max-width'], '100%');
});

test('HB-88: a tap opens the native dialog and puts focus back on the folder, with no timers', () => {
  assert.match(js, /\.showModal\(\)/);
  assert.match(js, /querySelectorAll\('\.toy-folder'\)/);
  assert.match(js, /photo\.close\(\)/, 'the close button shuts it');
  assert.match(js, /folder\.focus\(\)/, 'closing hands focus back to the folder');
  assert.doesNotMatch(js, /setTimeout|setInterval|requestAnimationFrame/);
});

test('HB-301: the four folders sit in one row under the privacy note on a phone, 44px to tap', () => {
  const rule = declaredAt('.toy-folder', 23.4);
  assert.equal(rule.display, 'block', 'the folders show on a phone');
  assert.equal(rule.position, 'static', 'they are grid items like the ball');
  assert.equal(rule['grid-area'], '7 / 1 / 8 / -1', 'one row under the privacy note');
  for (const f of FOLDERS) assert.ok(declaredAt(`.toy-${f.name}`, 23.4)[/lab|mirror/.test(f.name) ? 'margin-right' : 'margin-left'], `the ${f.name} folder has its own spot in the row`);
  assert.equal(declaredAt('.toy-folder', 23.4)['--hy'], '6px');
});
