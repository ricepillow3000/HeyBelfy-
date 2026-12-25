import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, blocks, outsideMedia, offDesk } from './source.mjs';
import { declared } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
const between = (head, tail) => { const a = html.indexOf(head); return html.slice(a, html.indexOf(tail, a)); };
const bar = between('<nav class="taskbar"', '</nav>');
const icons = between('<nav class="desk-icons"', '</nav>');
const FILES = [['lab', 'lab day.jpg'], ['nap', 'nap time.jpg'], ['mirror', 'mirror check.jpg'], ['meetup', 'mj.jpg']];

test('John 2026-12-23, still "more organized": the seal, computer, ball, floppy and bin line up on one shelf in the stickers window, so no toy is loose in the notes or on the desk', () => {
  const shelf = between('<div class="toys">', '</article>');
  assert.match(shelf, /class="px-seal"[\s\S]*class="toy toy-pc"[\s\S]*class="toy toy-ball"[\s\S]*class="toy toy-floppy"[\s\S]*class="toy toy-bin"/);
  assert.doesNotMatch(between('<section class="note"', '</section>'), /class="toy /);
  assert.equal(declared('.toys').display, 'flex', 'side by side');
  assert.equal(declared('.toys')['flex-wrap'], 'wrap', 'on one line, and a second one only when the text is too big to fit');
});

test('John 2026-12-22, "mimic the menu bar bottom left", and John 2026-12-23, "my room" opens her bedroom: on a laptop the taskbar is a thin 30px Win98 bar in Belfy icy, with a square start, a quick launch row and the tray at the right', () => {
  assert.equal(declared(':root', desk)['--bar'], '1.875rem', 'a 30px bar on a laptop');
  assert.doesNotMatch(offDesk, /--bar:1\.875rem/, 'phones and tablets keep their taskbar');
  assert.equal(declared('.taskbar').background, 'var(--icy)', 'a flat soft cream');
  assert.equal(declared('.taskbar', desk).background, undefined, 'the same one on a laptop');
  assert.equal(declared('.taskbar').color, 'var(--ink)');
  assert.ok(ratio(resolve('var(--ink)'), resolve('var(--icy)')) >= 4.5, 'ink words read on the icy bar');
  const start = declared('.taskbar .start', desk);
  assert.equal(start['border-radius'], '0', 'a square Win98 start, not the pill');
  assert.equal(start['box-shadow'], 'var(--btn)', 'with the same raised bevel as every Win98 button');
  assert.match(declared('.taskbar .start', desk).background ?? '', /url\("data:image\/svg\+xml/, 'a tiny pixel seal in front of the word');
  const quick = bar.match(/<span class="quick" role="group" aria-label="quick launch">([\s\S]*?)<\/span>/);
  assert.ok(quick, 'a quick launch row in the taskbar');
  const links = [...quick[1].matchAll(/<a class="bevel" href="(#[\w-]+)" aria-label="([^"]+)"><svg ([^>]*)>/g)];
  assert.deepEqual(links.map((m) => [m[1], m[2]]), [['#top', 'show desktop'], ['#alarm', 'my room'], ['#founder', "john's note"]]);
  for (const [, , , attrs] of links) assert.match(attrs, /width="16" height="16"[\s\S]*aria-hidden="true"/, 'tiny 16px pixel art the label speaks for');
  assert.ok(bar.indexOf('class="quick"') < bar.indexOf('class="glossy join-now"'), 'the quick launch row sits right after start, like Win98');
  assert.equal(declared('.quick', outsideMedia).display, 'none', 'phones keep their taskbar');
  assert.equal(declared('.quick', desk).display, 'flex');
});

test('John 2026-12-22, "mimic the icons": the desk icons are 32px pictures snapped to a 70px step', () => {
  assert.equal(declared('.desk-icon svg').width, '2rem');
  assert.equal(declared('.desk-icons', desk)['grid-auto-rows'], '4.375rem', 'icons snap to a 70px step');
  assert.equal(declared('.desk-icon span')['white-space'], 'nowrap', 'a long file name stays on one line, so it never runs into the next icon');
});

test('John 2026-12-22, "make the files of us like icon application": the four photo files are desk icons with their file name under them, and still open their photos', () => {
  for (const [name, title] of FILES) {
    const file = icons.match(new RegExp(`<button type="button" class="toy toy-folder toy-${name}" ([^>]*)><svg ([^>]*)>[\\s\\S]*?</svg><span>([^<]+)</span></button>`));
    assert.ok(file, `${title} sits in the desk icon column`);
    assert.equal(file[3], title, 'the label is the file name from its photo window');
    assert.match(file[1], new RegExp(`aria-controls="photo-${name}"`));
    assert.match(file[2], /width="32" height="32"/);
  }
  assert.doesNotMatch(between('<div class="welcome-page">', '<nav class="desk-icons"'), /toy-folder/, 'the welcome window no longer carries the files');
});
