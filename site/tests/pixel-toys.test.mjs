import { test } from 'node:test';
import assert from 'node:assert/strict';
import { blocks, html, css, js } from './source.mjs';
import { declared, declaredAt } from './css.mjs';
import { table } from '../sound.js';

const from = html.indexOf('<article class="tile tile-stickers');
const stickers = html.slice(from, html.indexOf('</article>', from));

const hero = html.slice(html.indexOf('<section class="hero"'), html.indexOf('<section class="meet"'));
const SIZES = [23.4, 48, 64, 90];
const px = (v) => parseFloat(v) * 16;

test('John 2026-12-25: beside Belfy stand a clean time machine, a frameless picture with no box behind it, and the matterhorn, a stamp like the seal photos', () => {
  assert.match(hero, /<button class="time-machine"/);
  assert.match(hero, /<button class="mountain"/);
  assert.doesNotMatch(stickers, /class="mountain"/);
  assert.doesNotMatch(html + css, /mountain-label/, 'no caption box under the matterhorn');
  for (const rem of SIZES) {
    const d = declaredAt('.time-machine', rem);
    for (const prop of ['background', 'box-shadow', 'border', 'border-radius']) assert.ok(['none', '0', 'transparent', undefined].includes(d[prop]), `time machine at ${rem}rem: ${prop} is ${d[prop]}`);
    for (const prop of ['border', 'aspect-ratio', 'padding']) assert.equal(declaredAt('.mountain', rem)[prop], declaredAt('.gif', rem)[prop], `the same stamp ${prop} as the seal stickers`);
  }
});

test('John 2026-12-25: the time machine is as big as the photo above it on a phone, 72px on a tablet and 88px on a laptop, and every sticker and toy is at least 44px to tap', () => {
  for (const rem of SIZES) assert.equal(declaredAt('.time-machine img', rem).width, 'var(--toy)');
  assert.deepEqual([23.4, 60].map((rem) => declaredAt('.hero', rem)['--toy']), ['var(--photo)', '4.5rem']);
  assert.equal(declared('.hero', blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n'))['--toy'], '5.5rem');
  const phone = declaredAt('.time-machine', 23.4);
  assert.ok(px(phone['min-width']) >= 44 && px(phone['min-height']) >= 44, 'the time machine is at least 44px');
  for (const rem of SIZES) {
    const toy = declaredAt('.toys>*', rem);
    assert.ok(px(toy['min-width']) >= 44 && px(toy['min-height']) >= 44, `the seal and the toys get a 44px tap at ${rem}rem, not bigger art`);
  }
  const sheet = declaredAt('.sheet', 20);
  assert.equal(sheet['grid-template-columns'], 'repeat(2,minmax(0,1fr))');
  assert.deepEqual([sheet.gap, sheet.padding, declaredAt('.gif', 20)['aspect-ratio']], ['var(--s3)', 'var(--s3)', '4/3']);
  const stamp = (320 - 2 * 20 - 2 * 5 - 3 * 12) / 2;
  assert.ok(stamp * 0.75 >= 44, 'even on a 320px phone a sticker is 44px tall');
});

test('HB-81: the time machine and the matterhorn show a press-down and a plain focus ring on themselves, with no blur or glow', () => {
  for (const [sel, art] of [['.mountain', 'svg'], ['.time-machine', 'img']]) {
    assert.match(declaredAt(`${sel}:focus-visible`, 90).outline ?? '', /solid/, `${sel} has a focus outline`);
    assert.match(declaredAt(`${sel}:active ${art}`, 90).translate ?? '', /\S/, `${sel} presses down`);
  }
  assert.doesNotMatch(css, /\.(mountain|time-machine)[^{]*\{[^}]*(blur|drop-shadow|filter)/);
});

test('John 2026-12-23: the hero keeps only the four photo files, the pixel seal and the other toys share one shelf in the stickers window, and they all hop when tapped, the toys with a tiny sound and the seals without one', () => {
  const toys = (text) => [...text.matchAll(/<button type="button" class="toy toy-([\w -]+)"/g)].map((m) => m[1]);
  assert.deepEqual(toys(hero), ['folder toy-lab', 'folder toy-nap', 'folder toy-mirror', 'folder toy-meetup']);
  assert.deepEqual(toys(stickers), ['pc', 'ball', 'floppy', 'bin']);
  assert.equal(toys(html).length, 8, 'and no toy anywhere else');
  assert.equal([...stickers.matchAll(/<svg class="px-seal"/g)].length, 1);
  assert.equal([...html.matchAll(/<svg class="px-seal"/g)].length, 1, 'one pixel seal on the page');
  assert.match(js, /closest\('\.prop, \.time-machine, \.mountain, \.px-seal, \.toy, \.gif'\)/, 'a tap on any of them hops');
  assert.ok(table.some(([ev, on]) => ev === 'click' && on === '.toy'), 'the toys have a sound');
});

test('HB-84: the bin, the floppy and the old computer are real buttons with their labels, so the keyboard can poke them', () => {
  for (const [name, label] of [['bin', 'Recycle bin: tap to wobble it'], ['floppy', 'Floppy disk: tap to hop it'], ['pc', 'Old computer: tap to blink its screen']]) {
    const button = html.match(new RegExp(`<button type="button" class="toy toy-${name}" aria-label="([^"]*)"><svg ([^>]*)>`));
    assert.ok(button, `the ${name} is a button`);
    assert.equal(button[1], label);
    assert.match(button[2], /aria-hidden="true"/, 'the art hides from screen readers, the button speaks');
    assert.doesNotMatch(button[2], /role=|aria-label/);
  }
});
