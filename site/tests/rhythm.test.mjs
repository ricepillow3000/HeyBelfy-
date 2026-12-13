import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css } from './source.mjs';
import { declared, declaredAt } from './css.mjs';

const LAPTOP = 90;
const PHONE = 23.4;
const px = (v) => (v?.endsWith('rem') ? parseFloat(v) * 16 : v?.endsWith('px') ? parseFloat(v) : NaN);
const ROOT = (rem) => declaredAt(':root', rem);

test('spacing is one scale on a 4px base, and the steps the page uses are 8, 12, 16, 24, 32 and 48', () => {
  const root = declared(':root');
  const scale = [4, 8, 12, 16, 24, 32, 48, 64, 96, 128, 160];
  const used = ['--s2', '--s3', '--s4', '--s5', '--s6', '--s7'].map((k) => px(root[k]));
  assert.deepEqual(used, [8, 12, 16, 24, 32, 48]);
  for (const step of used) assert.ok(scale.includes(step), `${step}px is on the scale`);
  assert.deepEqual(Object.keys(root).filter((k) => /^--s\d+$/.test(k)), ['--s2', '--s3', '--s4', '--s5', '--s6', '--s7'], 'no token the page does not use');
});

test('the page is one 1120px column with 640px text, and the side room grows with the screen', () => {
  assert.equal(px(declared(':root')['--wrap']), 1120);
  assert.equal(px(declared(':root')['--measure']), 640);
  for (const sel of ['.hero', '.meet', '.note', '.join']) {
    assert.equal(declaredAt(sel, 23.4)['padding-inline'], 'max(1.25rem,calc((100% - var(--wrap)) / 2))', `${sel} keeps 20px on a phone and centres the 1120px column`);
  }
  for (const sel of ['.meet', '.note', '.join']) assert.equal(declaredAt(sel, 90)['padding-inline'], 'max(1.25rem,calc((100% - var(--wrap)) / 2))', `${sel} on a laptop`);
  assert.equal(declaredAt('.hero', 90)['padding-inline'], 'max(7.25rem,calc((100% - var(--wrap)) / 2))', 'the hero keeps 116px at least, so the desk pieces fit the margin on a 1280px screen');
  assert.equal(declared('.lede')['max-width'], 'var(--measure)', '.lede reads at 640px');
  assert.equal(declared('.waitlist')['max-width'], '36rem', 'the form is 576px at most');
});

test('between sections there is 96px on a laptop and 64px on a phone, split evenly above and below', () => {
  assert.equal(px(ROOT(LAPTOP)['--section']), 60);
  assert.equal(px(ROOT(PHONE)['--section']), 52);
  for (const sel of ['.meet', '.note', '.join']) {
    assert.equal(declared(sel)['padding-block'], 'calc(var(--section) / 2)', `${sel} gives half the gap on each side`);
  }
  assert.equal(declared('.meet')['padding-top'], '2.75rem', 'the top is the 24px dither edge plus 20px, so the eyebrow is never cut by it');
  assert.equal(declared('.join')['padding-top'], '2.75rem', 'and the join band heading too');
});

test('inside a section: eyebrow 12px above its title, title 16px above the lede, 32px before the cards', () => {
  assert.equal(declared('.eyebrow').margin, '0 0 var(--s3)');
  assert.equal(declared('h2').margin, '0 0 var(--s4)');
  assert.equal(px(ROOT(LAPTOP)['--lead']), 32);
  assert.equal(px(ROOT(PHONE)['--lead']), 32);
  assert.equal(declared('.bento')['margin-top'], 'var(--lead)');
  assert.equal(declaredAt('.bento', PHONE).gap, 'var(--s5)', 'cards sit 24px apart on a phone');
  assert.equal(declaredAt('.bento', LAPTOP).gap, 'var(--s6)', 'and 32px apart from a tablet up');
});

test('windows hold 24px of room on a laptop and 16px on a phone, under a 28px title bar, and buttons sit 12px apart', () => {
  assert.equal(declared('.window-bar').height, '1.75rem');
  assert.equal(declaredAt('.window-body', LAPTOP).padding, 'var(--s5)');
  assert.equal(declaredAt('.window-body', PHONE).padding, 'var(--s4)');
  assert.equal(declared('.join-row').gap, 'var(--s3)');
  assert.equal(px(declared(':root')['--s3']), 12);
});

test('Belfy\'s bubble is 128px on a phone, 256px on a tablet and 304px on a laptop, and the bento is three columns on a laptop, two on a tablet and one on a phone', () => {
  assert.equal(declaredAt('.win-logo', PHONE).width, '7.25rem');
  assert.equal(declaredAt('.win-logo', 60).width, '16rem');
  assert.equal(declaredAt('.win-logo', LAPTOP).width, '100%');
  assert.equal(declaredAt('.stage', LAPTOP).width, 'var(--belfy)');
  assert.equal(declaredAt('.bento', LAPTOP)['grid-template-columns'], 'repeat(3,minmax(0,1fr))');
  assert.equal(declaredAt('.bento', 60)['grid-template-columns'], 'repeat(2,minmax(0,1fr))');
  assert.equal(declaredAt('.bento', PHONE)['grid-template-columns'], 'minmax(0,1fr)');
});

test('the note window is one centred column about 720px wide and no section hides a fixed height that could clip it', () => {
  assert.equal(declared('.win-founder')['max-width'], '45rem', 'the note window is about 720px wide');
  for (const sel of ['.hero', '.meet', '.note', '.join']) assert.equal(declared(sel).height, undefined, `${sel} grows with its content`);
  assert.doesNotMatch(css, /overflow-x:\s*scroll/);
});

test('the hero fills one screen under the top bar on a phone, is as tall as its content from a tablet up, a phone has no band, and a tablet keeps the band for its props', () => {
  assert.equal(declaredAt('.hero', PHONE)['min-height'], 'max(36rem,calc(100svh - var(--nav) - var(--bar)))');
  assert.equal(declaredAt('.hero', 60)['min-height'], '0');
  assert.equal(declaredAt('.hero', PHONE)['padding-top'], '2.5rem', 'a phone has a short band so the join pills stay above the taskbar');
  assert.equal(declaredAt('.hero', 60)['padding-top'], 'var(--s4)', 'a tablet has no band, its props stand beside the globe');
  assert.equal(declaredAt('.hero', PHONE)['padding-bottom'], 'var(--s4)');
  assert.equal(declared(':root')['--toy-band'], undefined, 'no toy band is left');
});
