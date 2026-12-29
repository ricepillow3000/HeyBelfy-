import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, blocks, offDesk } from './source.mjs';
import { declared } from './css.mjs';
import { flat, resolve, ratio } from './colour.mjs';

const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
const between = (head, tail) => { const a = html.indexOf(head); return html.slice(a, html.indexOf(tail, a)); };
const bar = between('<nav class="taskbar"', '</nav>');
const icons = between('<nav class="desk-icons"', '</nav>');
const FILES = [['sandworm', 'sandworm.jpg'], ['nap', 'nap time.jpg'], ['mirror', 'mirror check.jpg'], ['meetup', 'mj.jpg'], ['build', 'where we build.jpg']];

test('John 2026-12-23, still "more organized": the seal, computer, mine, floppy and bin line up on one shelf in the stickers window, so no toy is loose in the notes or on the desk', () => {
  const shelf = between('<div class="toys">', '</article>');
  assert.match(shelf, /class="px-seal"[\s\S]*class="toy toy-pc"[\s\S]*class="toy toy-mine"[\s\S]*class="toy toy-floppy"[\s\S]*class="toy toy-bin"/);
  assert.doesNotMatch(between('<section class="note"', '</section>'), /class="toy /);
  assert.equal(declared('.toys').display, 'flex', 'side by side');
  assert.equal(declared('.toys')['flex-wrap'], 'wrap', 'on one line, and a second one only when the text is too big to fit');
});

const full = (v) => flat(v).replace(/^#(\w)(\w)(\w)$/, '#$1$1$2$2$3$3');

test('John 2026-12-27, "make the bottom bar exactly like this": on a laptop the bar is a thin 28px strip, start is a square button in the left corner and the calendar and clock sit at the right, all easy to read', () => {
  assert.equal(declared(':root', desk)['--bar'], '1.75rem', 'a 28px bar on a laptop');
  assert.equal(declared(':root', offDesk)['--bar'], '3rem', 'phones and tablets keep a bar tall enough for a thumb');
  assert.doesNotMatch(offDesk, /--bar:1\.75rem/);
  assert.equal(declared('.taskbar', desk).background, undefined, 'the same white bar as everywhere');
  for (const words of ['.taskbar', '.start', '.tray-clock']) assert.ok(ratio(resolve(full(declared(words).color)), resolve(full(declared('.taskbar').background))) >= 4.5, `${words} reads on the bar`);
  const start = declared('.start');
  assert.equal(start['border-radius'], undefined, 'a square Win98 start, not the pill');
  assert.equal(flat(start['box-shadow']), 'inset -1px -1px #C0C0C0,inset 1px 1px #F0F0F0', 'a thin raised edge');
  assert.equal(flat(declared('.start[aria-expanded=true]')['box-shadow']), 'inset 2px 2px #808080,inset -2px -2px #FFFFFF', 'that stays pushed in while its menu is open');
  assert.match(bar, /<button class="start"[^>]*><img src="img\/bar-start\.svg" width="16" height="16" alt=""[^>]*>Start<\/button>/, 'a tiny picture in front of the word');
  assert.equal(declared('.tray')['margin-left'], 'auto', 'the tray is pushed to the right end');
  assert.equal(declared('.start-menu', offDesk).left, '0', 'and the menu is glued to the left edge, right above start');
  assert.equal(declared('.start-menu', desk).left, undefined, 'on the laptop too');
});

test('John 2026-12-27, "copy exactly how the Windows 98 logos look": the desk icons are 32px pictures snapped to a 70px step', () => {
  for (const sel of ['.desk-icon img', '.desk-icons .toy img']) assert.deepEqual([declared(sel).width, declared(sel).height, declared(sel)['image-rendering']], ['2rem', '2rem', 'pixelated'], sel);
  assert.equal(declared('.desk-icons', desk)['grid-auto-rows'], '4.375rem', 'icons snap to a 70px step');
  assert.equal(declared('.desk-icon span')['white-space'], 'nowrap', 'a long file name stays on one line, so it never runs into the next icon');
});

test('John 2026-12-22, "make the files of us like icon application": the five photo files are desk icons with their file name under them, and still open their photos', () => {
  for (const [name, title] of FILES) {
    const file = icons.match(new RegExp(`<button type="button" class="toy toy-folder toy-${name}" ([^>]*)><img ([^>]*)><span>([^<]+)</span></button>`));
    assert.ok(file, `${title} sits in the desk icon column`);
    assert.equal(file[3], title, 'the label is the file name from its photo window');
    assert.match(file[1], new RegExp(`aria-controls="photo-${name}"`));
    assert.equal(file[2], 'src="img/desk-picture.svg" width="32" height="32" alt="" draggable="false" decoding="async"');
  }
  assert.doesNotMatch(between('<div class="welcome-page">', '<nav class="desk-icons"'), /toy-folder/, 'the welcome window no longer carries the files');
});
