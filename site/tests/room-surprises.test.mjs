import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, motion } from './source.mjs';
import { declared, rulesIn } from './css.mjs';
import { table } from '../sound.js';
import { boot, node } from './boot.mjs';

test('each room has one calm surprise to find: the pillow dents, the lamp lights, the plant rustles, the blanket ruffles, the door opens a crack, and her pixel Belfy hums when tapped', () => {
  const spots = [...html.matchAll(/<button class="spot (spot-\w+)" type="button"([^>]*)>/g)].map((m) => [m[1], m[2]]);
  assert.deepEqual(spots.map(([name]) => name), ['spot-pillow', 'spot-blanket', 'spot-lamp', 'spot-plant', 'spot-door']);
  for (const [name, attrs] of spots) assert.match(attrs, /aria-label="[^"]+"/, `${name} says what it does`);
  const hidden = [...html.matchAll(/<i class="(dent|glow|crack)" id="([\w-]+)" hidden aria-hidden="true"><\/i>/g)].map((m) => m[2]);
  assert.deepEqual(hidden, ['dent-bed', 'glow-desk', 'crack-door'], 'three pieces start hidden and wait for a tap');
  assert.equal((html.match(/<button class="belfy-px" type="button" aria-label=/g) || []).length, 4, 'a hum under every pixel Belfy');
  assert.ok(table.some(([ev, sel, name]) => ev === 'click' && sel === '.belfy-px' && name === 'hum'), 'a tapped pixel Belfy hums');
  assert.ok(table.some(([ev, sel]) => ev === 'click' && sel === '.spot'), 'and every spot has a sound');
});

test('tapping a reveal spot shows its piece and tapping again hides it, keeping aria-pressed true; a pulse spot only plays its little motion on its room', () => {
  const lamp = node({ dataset: { reveal: 'glow-desk' }, attrs: {}, setAttribute(k, v) { this.attrs[k] = v; } });
  const glow = node({ hidden: true });
  const room = node({ getAnimations: () => [] });
  const blanket = node({ dataset: { pulse: 'ruffle' }, parentElement: room });
  const added = [];
  room.classList.add = (c) => added.push(c);
  boot({ lists: { '.spot': [lamp, blanket] }, pieces: { '#glow-desk': glow } });
  lamp.fire('click');
  assert.equal(glow.hidden, false, 'the lamp comes on');
  assert.equal(lamp.attrs['aria-pressed'], true);
  lamp.fire('click');
  assert.equal(glow.hidden, true, 'and goes off again');
  assert.equal(lamp.attrs['aria-pressed'], false);
  blanket.fire('click');
  assert.deepEqual(added, ['ruffle']);
});

test('the surprises move only with motion allowed: the blanket ruffles and the plant sways a hair, the lit things fade in .3s, and with reduced motion they simply appear', () => {
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.ruffle .room'))?.decls.animation, 'ruffle .5s ease-in-out');
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.sway .room'))?.decls.animation, 'sway .6s ease-in-out');
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.glow:not([hidden])'))?.decls.animation, 'enter .3s ease');
  assert.match(css, /@keyframes sway\{30%\{rotate:-\.6deg\}70%\{rotate:\.6deg\}\}/);
  assert.equal(declared('.glow[hidden]').display, 'none', 'hidden stays hidden');
});

test('every hotspot reveals a piece in its OWN card and is big enough to hit: at least 44 by 44px, at laptop and phone card sizes; her pixel Belfy gets a larger invisible hit area', () => {
  const cards = [...html.matchAll(/<article class="tile ([^"]*)"[^>]*>([\s\S]*?)<\/article>/g)].map((m) => ({ name: m[1].split(' ').find((c) => c.startsWith('tile-') && c !== 'tile-wide'), body: m[2] }));
  for (const card of cards) for (const [, target] of card.body.matchAll(/data-reveal="([\w-]+)"/g)) assert.ok(card.body.includes(`id="${target}"`), `${card.name}: ${target} lives in the same card`);
  const placeSize = { 1440: { 'tile-alarm': [650, 390], 'tile-study': [345, 207], 'tile-cheer': [347, 208], 'tile-checkin': [345, 207] }, 360: { 'tile-alarm': [320, 192], 'tile-study': [320, 192], 'tile-cheer': [320, 192], 'tile-checkin': [320, 192] }, 375: { 'tile-alarm': [335, 201], 'tile-study': [335, 201], 'tile-cheer': [335, 201], 'tile-checkin': [335, 201] } };
  for (const [screen, sizes] of Object.entries(placeSize)) {
    const spots = [...css.matchAll(/\.(tile-\w+) \.spot-\w+\{([^}]*)\}/g)];
    assert.equal(spots.length, 5, 'all five hotspots are measured');
    for (const [, name, vars] of spots) {
      const [pw, ph] = sizes[name];
      const pct = (k) => parseFloat(vars.match(new RegExp(String.raw`--${k}:([\d.]+)%`))[1]) / 100;
      const [w, h] = [pct('lw') * pw, pct('lh') * ph];
      assert.ok(Math.min(w, h) >= 44, `${name} at ${screen}: a hotspot is ${w.toFixed(0)}x${h.toFixed(0)}px`);
    }
  }
  assert.match(css, /\.belfy-px::before\{content:"";position:absolute;inset:-\.5rem\}/, 'her hit area is bigger than she looks');
});

test('a css transition running on a room when you tap (the focus ease) never stops the ruffle or the sway: only animations count as already playing', () => {
  const transition = { transitionProperty: 'opacity', effect: { getComputedTiming: () => ({ iterations: 1 }) }, finished: new Promise(() => {}), currentTime: 2 };
  const room = node({ getAnimations: () => [transition] });
  const blanket = node({ dataset: { pulse: 'ruffle' }, parentElement: room });
  const added = [];
  room.classList.add = (c) => added.push(c);
  boot({ lists: { '.spot': [blanket] } });
  blanket.fire('click');
  assert.deepEqual(added, ['ruffle']);
  assert.equal(transition.currentTime, 2);
});

test('hotspots and the pixel Belfy wear no button chrome at rest: a hotspot is invisible (no background, border or shadow) and she is flat art (no border, no raised edge), so every visible button is still a bevel or one of the pills', () => {
  const spot = declared('.spot');
  assert.deepEqual([spot.background, spot.border, spot['box-shadow']], ['none', '0', undefined]);
  const sprite = declared('.belfy-px');
  assert.equal(sprite.border, '0');
  assert.equal(sprite['box-shadow'], undefined);
  assert.equal(sprite.background, 'none', 'never a button face');
  assert.doesNotMatch(JSON.stringify(sprite), /bevel/);
});

test('the hum bubbles in a room never cover her or a hotspot: they are art and take no taps', () => {
  assert.match(css, /\.place \.noise\{[^}]*white-space:nowrap;pointer-events:none\}/);
});
