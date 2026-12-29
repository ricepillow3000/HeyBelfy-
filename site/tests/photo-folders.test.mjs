import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { html, css, js, blocks, outsideMedia, offDesk } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

const hero = html.slice(html.indexOf('<section class="hero"'), html.indexOf('<section class="meet"'));
const FOLDERS = [
  { name: 'sandworm', title: 'sandworm.jpg', file: 'sandworm', alt: 'a selfie with a big plush sandworm', size: [360, 480] },
  { name: 'nap', title: 'nap time.jpg', file: 'nap-time', alt: 'my teammate napping', size: [314, 480] },
  { name: 'mirror', title: 'mirror check.jpg', file: 'mirror-check', alt: "john's mirror selfie with two seal stickers", size: [360, 480] },
  { name: 'meetup', title: 'mj.jpg', file: 'mj-mirror', alt: 'mj taking a mirror selfie', size: [407, 480] },
  { name: 'build', title: 'where we build.jpg', file: 'where-we-build', alt: 'our desk at night, with a white computer, a keyboard and a mic', size: [480, 471] },
];

test('HB-88: the page has five photo files on the desk, each a real button that says which photo it opens (John 2026-12-27: with a real Win98 looking picture and its name under it)', () => {
  assert.equal([...html.matchAll(/class="toy toy-folder /g)].length, 5, 'five folders');
  assert.equal([...hero.matchAll(/class="toy toy-folder /g)].length, 5, 'HB-343: all five folders sit together on the hero desk, up top');
  assert.doesNotMatch(hero, /class="toy toy-(?!folder)/, 'HB-343: the ball, floppy, computer and bin live further down the page, not in the hero');
  for (const f of FOLDERS) {
    const open = html.match(new RegExp(`<button type="button" class="toy toy-folder toy-${f.name}" ([^>]*)><img ([^>]*)><span>([^<]*)</span></button>`));
    assert.ok(open, `the ${f.name} folder is a button`);
    assert.match(open[1], new RegExp(`aria-label="${f.title}, tap to open"`));
    assert.match(open[1], new RegExp(`aria-controls="photo-${f.name}"`));
    assert.match(open[1], /aria-haspopup="dialog"/);
    assert.equal(open[2], 'src="img/desk-picture.svg" width="32" height="32" alt="" draggable="false" decoding="async"', 'the art hides from screen readers, the button speaks');
    assert.equal(open[3], f.title, 'the file name sits under the picture');
  }
});

test('John 2026-12-27, "copy exactly how the Windows 98 logos look": the five photo files wear one same picture, the way Win98 draws one kind of file, and it is not the picture of my room, the note or updates', () => {
  const art = (n) => readFileSync(new URL(`../img/desk-${n}.svg`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
  assert.equal([...html.matchAll(/<img src="img\/desk-picture\.svg"/g)].length, FOLDERS.length, 'only the photo files wear it');
  assert.equal(art('picture').replace(/<path fill="#[0-9A-F]{6}" d="(?:M\d+ \d+h\d+v1h-\d+z)+"\/>/g, ''), '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" shape-rendering="crispEdges"></svg>\n', 'only square pixels');
  assert.equal(new Set(['picture', 'room', 'note', 'updates'].map(art)).size, 4);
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

test('HB-343: the five photo files sit in the laptop desk icon column and stay hidden below a laptop (John 2026-12-22, "make the files of us like icon application")', () => {
  const laptop = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
  assert.equal(declared('.desk-icons', offDesk).display, 'none', 'tablets and phones keep the desk icons hidden');
  assert.equal(declared('.desk-icons', laptop).display, 'grid');
  const icons = html.slice(html.indexOf('<nav class="desk-icons"'), html.indexOf('</nav>', html.indexOf('<nav class="desk-icons"')));
  for (const f of FOLDERS) assert.match(icons, new RegExp(`class="toy toy-folder toy-${f.name}"`), `the ${f.name} file is a desk icon`);
  for (const f of FOLDERS) assert.deepEqual(declared(`.toy-${f.name}`), {}, `the ${f.name} file is placed by the icon column, not by hand`);
  assert.ok(parseFloat(declared('.desk-icons .toy', outsideMedia).width) * 16 >= 44 && parseFloat(declared('.desk-icons', laptop)['grid-auto-rows']) * 16 >= 44, 'each one is at least 44px to tap');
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
