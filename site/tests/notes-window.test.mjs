import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, blocks, outsideMedia } from './source.mjs';
import { declared } from './css.mjs';
import { boot, node } from './boot.mjs';

const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
const note = html.match(/<section class="note"[\s\S]*?<\/section>/)[0];

const notes = ({ laptop = true, hash = '', menuOpen = false } = {}) => {
  const calls = [];
  const founder = node({
    parentElement: node({ contains: (el) => el === founder }),
    open: true,
    contains: (el) => el === founder,
    showModal() { assert.equal(this.open, false, 'a browser refuses to pop up a window that already counts as open'); this.open = true; calls.push('show'); },
    close() { this.open = false; calls.push('close'); this.fire('close'); },
    scrollIntoView() { calls.push('scroll'); },
    focus() {},
  });
  const menu = node({ hidden: !menuOpen });
  const link = { hash: '#founder', closest: () => null };
  const page = boot({ motion: laptop, pieces: { '.win-founder': founder, '#founder': founder.parentElement, '#start-menu': menu, '.start': node({ focus() {} }) }, lists: { dialog: [founder], '.tile, .window:not(.photo)': [founder] } });
  page.sandbox.location.hash = hash;
  const click = (sel, hit) => { for (const fn of page.windowEvents.click) fn({ preventDefault() {}, target: { closest: (s) => (s === sel ? hit : null) } }); };
  return { calls, founder, menu, page, open: () => click('a[href^="#"]', link), x: () => click('.bar-btn', node()), popped: () => founder.classList.contains('open') };
};

test('John 2026-12-27, "I want cleanliness": on a laptop the notes pop up in the middle, one at a time, over a dimmed page like the photos do', () => {
  const win = declared('.win-founder.open', desk);
  assert.deepEqual([win.position, win.margin, win.width, win['max-height']], ['fixed', 'auto', '40rem', 'calc(100svh - 2rem)']);
  assert.equal(declared('[data-phone] .win-founder:not(.open)', desk).display, 'none', 'closed until someone asks');
  for (const sel of ['.photo::backdrop', '.win-founder::backdrop']) assert.equal(declared(sel).background, 'rgba(20,28,51,.35)', `${sel}: the same dim as the photo windows`);
  assert.equal(declared('.win-founder.open .note-pages', desk).overflow, 'auto', 'on a short laptop only the letter scrolls, the title bar and the tabs stay');
});

test('nothing hangs around the open notes window on a laptop: no taped photos, no cat', () => {
  for (const sel of ['.win-founder .stick', '.cat']) assert.equal(declared(sel, desk).display, 'none', sel);
  assert.doesNotMatch(desk, /\.stick-(tl|tr|bl)|note-peak\{visibility/, 'and no leftover rules that place them');
});

test('nothing leaves an empty gray gap under the song button, and a song message still never moves anything: it shows in the space the window already has', () => {
  assert.equal(declared('.win-founder .byline', desk).position, 'relative');
  assert.deepEqual(declared('.win-founder .song-note', desk), { position: 'absolute', top: 'calc(100% + 2px)', 'min-height': '0' });
});

test('every note is named wherever you open them: the icon and the top link say our notes, and every tab shows', () => {
  assert.match(html, /<nav class="desk-icons"[\s\S]*?href="#founder">[\s\S]*?<span>our notes<\/span>/);
  assert.match(html, /<nav class="nav-links"[\s\S]*?<a href="#founder"><img [^>]*alt="our notes"><\/a>/);
  assert.match(note, />john's note<\/button>\s*<button[^>]*>mj's note<\/button>\s*<button[^>]*>ritojit's note<\/button>/);
  assert.equal((note.match(/<span class="caption">we(’|&#39;)re building her in public<\/span>/g) ?? []).length, 3, 'the line under every name is the same size');
});

test('the notes are a real dialog with a name, open in the page for phones and for no JavaScript', () => {
  assert.match(note, /<dialog class="window win-founder reveal" aria-label="notes" open>/);
  const base = declared('.win-founder', outsideMedia);
  assert.deepEqual([base.width, base.border], ['auto', '0'], 'without the browser\'s own dialog frame');
});

test('a notes link pops the window up once on a laptop and only scrolls on a phone', () => {
  const laptop = notes();
  laptop.open();
  laptop.open();
  assert.deepEqual(laptop.calls.filter((c) => c !== 'scroll'), ['show']);
  assert.equal(laptop.popped(), true);
  const phone = notes({ laptop: false });
  phone.open();
  assert.deepEqual(phone.calls, ['scroll']);
  assert.equal(phone.popped(), false);
});

test('the start menu shuts before the notes pop up, so it never waits behind the dim', () => {
  const run = notes({ menuOpen: true });
  run.open();
  assert.equal(run.menu.hidden, true);
});

test('the X closes the notes, and they are ready to open again', () => {
  const run = notes();
  run.open();
  run.x();
  assert.equal(run.popped(), false);
  assert.equal(run.founder.open, true, 'back in the page, where the css hides it on a laptop and shows it on a phone');
  run.open();
  assert.equal(run.popped(), true);
});

test('a click on the dimmed page closes the notes, a click on the letter does not, and neither does letting go outside after marking words', () => {
  const run = notes();
  run.open();
  run.founder.getBoundingClientRect = () => ({ left: 400, right: 1040, top: 85, bottom: 815 });
  const press = (from, to, x = 60) => { run.founder.fire('pointerdown', { target: from }); run.founder.fire('click', { target: to, detail: 1, clientX: x, clientY: 500 }); };
  press(node(), node());
  assert.equal(run.popped(), true);
  press(node(), run.founder);
  assert.equal(run.popped(), true, 'marking words in the letter and letting go outside');
  press(run.founder, run.founder, 410);
  assert.equal(run.popped(), true, 'the gray edge of the window is still the window');
  press(run.founder, run.founder);
  assert.equal(run.popped(), false);
});

test('the back button closes the notes', () => {
  const run = notes();
  run.open();
  run.page.sandbox.location.hash = '';
  for (const fn of run.page.windowEvents.popstate) fn({ type: 'popstate' });
  assert.equal(run.popped(), false);
});

test('making the browser smaller than a laptop puts the notes back in the page and stays on them', () => {
  const run = notes();
  run.open();
  const sizes = run.page.media.filter((m) => m.q.includes('min-width: 80rem'));
  for (const m of sizes) m.query.matches = false;
  for (const m of sizes.filter((d) => d.type === 'change')) m.fn();
  assert.equal(run.popped(), false);
  assert.equal(run.calls.at(-1), 'scroll');
});
