import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html } from './source.mjs';

const BED = 'she hides and hums till you find her';
const DESK = 'she nudges you, then does her own thing';
const cards = [...html.matchAll(/<article class="tile ([^"]*)"[^>]*>([\s\S]*?)<\/article>/g)].map((m) => ({ cls: m[1], body: m[2] }));
const card = (name) => cards.find((c) => c.cls.includes(name)).body;
const spot = (body) => body.match(/--bx:(\d+);--by:(\d+)/).slice(1).map(Number);
const hits = ([x, y], [l, t, r, b]) => x + 16 > l && x - 16 < r && y + 16 > t && y - 16 < b;

test('the bedroom and desk lines say what she really does: she hides in your room, and she checks in then does her own thing', () => {
  assert.match(html, new RegExp(`<h3 id="alarm-title">${BED}</h3>`));
  assert.match(html, new RegExp(`<h3 id="desk-title">${DESK}</h3>`));
  assert.doesNotMatch(html, /hums you awake|keeps you company/);
});

test('her labels name the new spots', () => {
  assert.match(card('tile-alarm'), /aria-label="Belfy hiding by the nightstand: tap to hear her hum"/);
  assert.match(card('tile-study'), /aria-label="Belfy off to the side of the desk: tap to hear her hum"/);
});

test('in the bedroom she is not on the bed, and at the desk she is not in front of the screen', () => {
  const mattress = [12, 51, 92, 84];
  const screen = [52, 40, 106, 70];
  assert.ok(!hits(spot(card('tile-alarm')), mattress), 'she stands on the bed');
  assert.ok(!hits(spot(card('tile-study')), screen), 'she stands in front of the screen');
});

test('each room has her own line in its bubble, all four differ and match the room', () => {
  const lines = { 'tile-alarm': 'found me! hm-hm~', 'tile-study': 'psst, water break?', 'tile-cheer': 'up here~', 'tile-checkin': 'welcome home!' };
  const said = Object.keys(lines).map((k) => card(k).match(/class="noise[^"]*"[^>]*>&ldquo;([^&]+)&rdquo;</)[1]);
  assert.deepEqual(said, Object.values(lines));
  assert.equal(new Set(said).size, 4);
});
