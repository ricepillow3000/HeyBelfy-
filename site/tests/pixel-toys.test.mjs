import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js } from './source.mjs';
import { declaredAt } from './css.mjs';
import { table } from '../sound.js';

const hero = html.slice(html.indexOf('<section class="hero"'), html.indexOf('<section class="meet"'));
const SIZES = [23.4, 48, 64, 90];
const px = (v) => parseFloat(v) * 16;

test('HB-81: the matterhorn and the time capsule are frameless pixel sprites, with no box behind them', () => {
  assert.match(hero, /<button class="mountain"/);
  assert.match(hero, /<button class="nokia"/);
  assert.doesNotMatch(hero, /mountain-label/, 'no caption box under the matterhorn');
  assert.doesNotMatch(css, /\.mountain-label/);
  for (const sel of ['.mountain', '.nokia']) {
    for (const rem of SIZES) {
      const d = declaredAt(sel, rem);
      for (const prop of ['background', 'box-shadow', 'border', 'border-radius']) assert.ok(['none', '0', 'transparent'].includes(d[prop]), `${sel} at ${rem}rem: ${prop} is ${d[prop]}`);
    }
  }
});

test('HB-81: the sprites are 64 to 80px on a laptop and 44 to 56px on a phone, each button at least 44px to tap', () => {
  const art = (sel, rem) => declaredAt(`${sel} svg`, rem);
  for (const rem of [48, 64, 90]) {
    assert.ok(px(art('.mountain', rem).width) >= 64 && px(art('.mountain', rem).width) <= 80, `matterhorn art at ${rem}rem: ${art('.mountain', rem).width}`);
    assert.ok(px(art('.nokia', rem).height) >= 64 && px(art('.nokia', rem).height) <= 80, `nokia art at ${rem}rem: ${art('.nokia', rem).height}`);
  }
  assert.ok(px(art('.mountain', 23.4).width) >= 44 && px(art('.mountain', 23.4).width) <= 56, `matterhorn art on a phone: ${art('.mountain', 23.4).width}`);
  assert.ok(px(art('.nokia', 23.4).height) >= 44 && px(art('.nokia', 23.4).height) <= 56, `nokia art on a phone: ${art('.nokia', 23.4).height}`);
  const pad = declaredAt('.px-seal', 90);
  assert.match(pad.padding ?? '', /var\(--hy\)/, 'seals and toys get a padded hit area, not bigger art');
  assert.equal(pad.margin, 'calc(var(--hy) * -1) calc(var(--hx) * -1)', 'and the padding is pulled back so the art stays put');
  assert.equal(declaredAt('.toy-ball', 90)['--hy'], '2px');
  assert.equal(declaredAt('.toy-folder', 90)['--hy'], '6px');
  for (const sel of ['.mountain', '.nokia']) assert.ok(px(declaredAt(sel, 23.4)['min-width']) >= 44 && px(declaredAt(sel, 23.4)['min-height']) >= 44, `${sel} is at least 44px`);
});

test('HB-81: the sprites show a press-down and a plain focus ring on themselves, with no blur or glow', () => {
  for (const sel of ['.mountain', '.nokia']) {
    assert.match(declaredAt(`${sel}:focus-visible`, 90).outline ?? '', /solid/, `${sel} has a focus outline`);
    assert.match(declaredAt(`${sel}:active svg`, 90).translate ?? '', /\S/, `${sel} presses down`);
  }
  assert.doesNotMatch(css, /\.(mountain|nokia)[^{]*\{[^}]*(blur|drop-shadow|filter)/);
});

test('HB-337: one pixel seal and three toys sit on the hero desk, the rest are spread over the page, and they all hop when tapped, each with its tiny sound', () => {
  assert.equal([...hero.matchAll(/<svg class="px-seal /g)].length, 1, 'one seal in the hero, not a pair');
  assert.equal([...hero.matchAll(/<(?:svg|button type="button") class="toy /g)].length, 3, 'the ball, the floppy and the old computer stay in the hero');
  assert.equal([...html.matchAll(/<(?:svg|button type="button") class="toy /g)].length, 8, 'all eight toys are still on the page, just not in one pile');
  assert.match(js, /closest\('\.prop, \.nokia, \.mountain, \.px-seal, \.toy'\)/, 'a tap on any of them hops');
  assert.ok(table.some(([ev, sel]) => ev === 'click' && sel === '.toy'), 'toys have a sound');
  assert.ok(table.some(([ev, sel]) => ev === 'click' && sel === '.px-seal'), 'seals squeak');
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
