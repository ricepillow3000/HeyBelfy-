import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js } from './source.mjs';
import { declaredAt } from './css.mjs';
import { table } from '../sound.js';

const from = html.indexOf('<article class="tile tile-stickers');
const stickers = html.slice(from, html.indexOf('</article>', from));

const hero = html.slice(html.indexOf('<section class="hero"'), html.indexOf('<section class="meet"'));
const SIZES = [23.4, 48, 64, 90];
const px = (v) => parseFloat(v) * 16;

test('John 2026-12-23: the toy phone is a clean time machine, a frameless picture with no box behind it; John 2026-12-27: the matterhorn is gone and no sticker wears a dotted frame', () => {
  assert.match(hero, /<button class="time-machine"/);
  assert.doesNotMatch(html + css + js, /mountain|matterhorn|note-peak|id="peak"/i, 'no mountain anywhere');
  for (const rem of SIZES) {
    for (const sel of ['.time-machine', '.gif']) {
      const d = declaredAt(sel, rem);
      for (const prop of ['background', 'box-shadow', 'border', 'border-radius']) assert.ok(['none', '0', 'transparent', undefined].includes(d[prop]), `${sel} at ${rem}rem: ${prop} is ${d[prop]}`);
    }
    assert.equal(declaredAt('.gif', rem).padding, '0', 'the picture fills the whole sticker');
  }
});

test('John 2026-12-23: the time machine is a bit bigger than the toy phone was so its clock face reads, 72px on a phone and 88px from a tablet up, and every sticker and toy is at least 44px to tap', () => {
  for (const [rem, size] of [[23.4, 72], [48, 88], [64, 88], [90, 88]]) {
    const art = declaredAt('.time-machine img', rem);
    assert.deepEqual([px(art.width), px(art.height)], [size, size], `time machine art at ${rem}rem`);
  }
  const phone = declaredAt('.time-machine', 23.4);
  assert.ok(px(phone['min-width']) >= 44 && px(phone['min-height']) >= 44, 'the time machine is at least 44px');
  for (const rem of SIZES) {
    const toy = declaredAt('.toys>*', rem);
    assert.ok(px(toy['min-width']) >= 44 && px(toy['min-height']) >= 44, `the seal and the toys get a 44px tap at ${rem}rem, not bigger art`);
  }
  const sheet = declaredAt('.sheet', 20);
  assert.equal(sheet['grid-template-columns'], 'repeat(3,minmax(0,1fr))');
  assert.deepEqual([sheet.gap, sheet.padding, declaredAt('.gif', 20)['aspect-ratio']], ['var(--s3)', 'var(--s3)', '4/3']);
  const stamp = (320 - 2 * 20 - 4 * 12) / 3;
  assert.ok(stamp * 0.75 >= 44, 'even on a 320px phone a sticker is 44px tall');
});

test('HB-81: the time machine shows a press-down, and it, the toys and the stickers show a plain focus ring on themselves, with no blur or glow', () => {
  for (const sel of ['.time-machine', '.toy', '.gif']) assert.match(declaredAt(`${sel}:focus-visible`, 90).outline ?? '', /solid/, `${sel} has a focus outline`);
  assert.match(declaredAt('.time-machine:active img', 90).translate ?? '', /\S/, 'the time machine presses down');
  assert.doesNotMatch(css, /\.(time-machine|gif)[^{]*\{[^}]*(blur|drop-shadow|filter)/);
});

test('John 2026-12-23: the hero keeps only the five photo files, the small drawn seal and the other toys share one shelf in the stickers window, and they all hop when tapped, the toys with a tiny sound and the seals without one', () => {
  const toys = (text) => [...text.matchAll(/<button type="button" class="toy toy-([\w -]+)"/g)].map((m) => m[1]);
  assert.deepEqual(toys(hero), ['folder toy-sandworm', 'folder toy-nap', 'folder toy-mirror', 'folder toy-meetup', 'folder toy-build']);
  assert.deepEqual(toys(stickers), ['pc', 'mine', 'floppy', 'bin']);
  assert.equal(toys(html).length, 9, 'and no toy anywhere else');
  assert.equal([...stickers.matchAll(/<img class="px-seal"/g)].length, 1);
  assert.equal([...html.matchAll(/class="px-seal\b/g)].length, 1, 'one small seal on the shelf and none anywhere else');
  assert.match(js, /closest\('\.prop, \.time-machine, \.px-seal, \.toy, \.gif'\)/, 'a tap on any of them hops');
  assert.ok(table.some(([ev, on]) => ev === 'click' && on === '.toy'), 'the toys have a sound');
});

test('HB-84: the bin, the floppy, the computer and the mine are real buttons with their labels, so the keyboard can poke them; John 2026-12-27: each wears a 32px Windows 98 picture', () => {
  for (const [name, label] of [['bin', 'Recycle bin: tap to wobble it'], ['floppy', 'Floppy disk: tap to hop it'], ['pc', 'Computer: tap to hop it'], ['mine', 'Mine from Minesweeper: tap to hop it']]) {
    const button = stickers.match(new RegExp(`<button type="button" class="toy toy-${name}" aria-label="([^"]*)"><img ([^>]*)></button>`));
    assert.ok(button, `the ${name} is a button`);
    assert.equal(button[1], label);
    assert.equal(button[2], `src="img/toy-${name}.svg" width="32" height="32" alt="" draggable="false" decoding="async"`, 'the art hides from screen readers, the button speaks');
  }
  assert.match(js, /toy\.matches\('\.toy-bin'\) \? \['wobble', 'wobble'\] : \['hop', 'hop'\]/, 'and each does what its label says');
});
