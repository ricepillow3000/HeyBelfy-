import { test } from 'node:test';
import assert from 'node:assert/strict';
import { blocks, css } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

const LAPTOP = 90;
const PHONE = 23.4;
const px = (v) => (v?.endsWith('rem') ? parseFloat(v) * 16 : v?.endsWith('px') ? parseFloat(v) : NaN);
const ROOT = (rem) => declaredAt(':root', rem);

test('spacing is one scale on a 4px base, and the steps the page uses are 8, 12, 16, 24 and 32', () => {
  const root = declared(':root');
  const scale = [4, 8, 12, 16, 24, 32, 48, 64, 96, 128, 160];
  const used = ['--s2', '--s3', '--s4', '--s5', '--s6'].map((k) => px(root[k]));
  assert.deepEqual(used, [8, 12, 16, 24, 32]);
  for (const step of used) assert.ok(scale.includes(step), `${step}px is on the scale`);
  assert.deepEqual(Object.keys(root).filter((k) => /^--s\d+$/.test(k)), ['--s2', '--s3', '--s4', '--s5', '--s6'], 'no token the page does not use');
});

test('the page is one 1120px column with 640px text, and the side room grows with the screen', () => {
  assert.equal(px(declared(':root')['--wrap']), 1120);
  assert.equal(px(declared(':root')['--measure']), 640);
  for (const sel of ['.hero', '.meet', '.note']) {
    assert.equal(declaredAt(sel, 23.4)['padding-inline'], 'max(1.25rem,calc((100% - var(--wrap)) / 2))', `${sel} keeps 20px on a phone and centres the 1120px column`);
  }
  for (const sel of ['.meet', '.note']) assert.equal(declaredAt(sel, 90)['padding-inline'], 'max(1.25rem,calc((100% - var(--wrap)) / 2))', `${sel} on a laptop`);
  assert.equal(declaredAt('.hero', 90)['padding-inline'], 'max(7.25rem,calc((100% - var(--wrap)) / 2))', 'the hero keeps 116px at least, so the desk pieces fit the margin on a 1280px screen');
  assert.equal(declared('.lede')['max-width'], 'var(--measure)', '.lede reads at 640px');
  assert.equal(declared('.waitlist')['max-width'], '36rem', 'the form is 576px at most');
});

test('between sections there is 96px or less on a laptop and 80px or less on a phone, split evenly above and below', () => {
  assert.equal(px(ROOT(LAPTOP)['--section']), 48);
  assert.equal(px(ROOT(PHONE)['--section']), 24);
  for (const sel of ['.meet', '.note']) {
    assert.equal(declared(sel)['padding-block'], 'calc(var(--section) / 2)', `${sel} gives half the gap on each side`);
  }
});

test('John 2026-12-23: the problem and the fix sit side by side like a pitch, so every window keeps the same gap: 24px on a phone, 32px between cards on a tablet, 20px on the laptop desk', () => {
  assert.equal(declared('h2').margin, '0 0 var(--s4)');
  assert.equal(declared('.meet').gap, 'var(--s5)', 'the problem window to the first card');
  assert.equal(declared('.bento')['margin-top'], undefined, 'and nothing added on top');
  assert.equal(declaredAt('.bento', PHONE).gap, 'var(--s5)');
  assert.equal(declaredAt('.bento', LAPTOP).gap, 'var(--s6)');
  const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem){').join('\n');
  assert.deepEqual([declared('main:not(.legal)', desk)['row-gap'], declared('.day', desk).gap], ['1.25rem', '1.25rem']);
});

test('windows hold 24px of room on a laptop and 16px on a phone, under a thin 20px Win98 title bar, and buttons sit 12px apart', () => {
  assert.equal(declared('.window-bar').height, '1.25rem', 'John 2026-12-27: thin like the notepad he sent');
  assert.equal(declaredAt('.window-body', LAPTOP).padding, 'var(--s5)');
  assert.equal(declaredAt('.window-body', PHONE).padding, 'var(--s4)');
  assert.equal(declared('.join-row').gap, 'var(--s3)');
  assert.equal(px(declared(':root')['--s3']), 12);
});

test('John 2026-12-23: the page is a pitch now, so cards are one column on a phone and two from a tablet up, with the desk, hallway and shelf in one row of three on a laptop; Belfy is 116px on a phone and 256px on a tablet', () => {
  assert.equal(declaredAt('.win-logo', PHONE).width, '7.25rem');
  assert.equal(declaredAt('.win-logo', 60).width, '16rem');
  assert.equal(declaredAt('.win-logo', LAPTOP).width, '100%');
  assert.equal(declaredAt('.stage', LAPTOP).width, 'var(--belfy)');
  for (const rem of [60, LAPTOP]) assert.equal(declaredAt('.bento', rem)['grid-template-columns'], 'repeat(2,minmax(0,1fr))');
  assert.equal(declared('.day', blocks(css, '@media (min-width:80rem) and (min-height:35rem){').join('\n'))['grid-template-columns'], 'repeat(3,minmax(0,1fr))');
  assert.equal(declaredAt('.bento', PHONE)['grid-template-columns'], 'minmax(0,1fr)');
});

test('the note window is one centred column about 720px wide and no section hides a fixed height that could clip it', () => {
  assert.equal(declared('.win-founder')['max-width'], '45rem', 'the note window is about 720px wide');
  for (const sel of ['.hero', '.meet', '.note']) assert.equal(declared(sel).height, undefined, `${sel} grows with its content`);
  assert.doesNotMatch(css, /overflow-x:\s*scroll/);
});

test('John 2026-12-23: the hero fills one screen under the top bar on a phone, with an 8px band so the longer line about Belfy still fits, and is as tall as its content from a tablet up', () => {
  assert.equal(declaredAt('.hero', PHONE)['min-height'], 'max(36rem,calc(var(--vh,100svh) - var(--nav) - var(--bar)))');
  assert.equal(declaredAt('.hero', 60)['min-height'], '0');
  assert.equal(declaredAt('.hero', PHONE)['padding-top'], 'var(--s2)', 'a phone has a short band so the join pills stay above the taskbar');
  assert.equal(declaredAt('.hero', 60)['padding-top'], 'var(--s4)', 'a tablet has no band, its props stand beside the globe');
  assert.equal(declaredAt('.hero', PHONE)['padding-bottom'], 'var(--s4)');
  assert.equal(declared(':root')['--toy-band'], undefined, 'no toy band is left');
});
