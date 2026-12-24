import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html } from './source.mjs';
import { table } from '../sound.js';

const BED = 'she\'d hide and hum till you find her';
const DESK = 'she\'d nudge you, then do her own thing';

test('the bedroom and desk lines say what she really does: she hides in your room, and she checks in then does her own thing', () => {
  assert.match(html, new RegExp(`<h3 id="alarm-title">${BED}</h3>`));
  assert.match(html, new RegExp(`<h3 id="desk-title">${DESK}</h3>`));
  assert.doesNotMatch(html, /hums you awake|keeps you company/);
});

test('John 2026-12-23: each small Belfy has her own label that says what she is doing in that room, and a tap makes her hum like the label says', () => {
  const doing = { good: /good day/, bad: /bad day/, bed: /hiding/, desk: /nudging/, door: /saying hi/, shelf: /up/ };
  const labels = Object.fromEntries([...html.matchAll(/src="img\/place-(\w+)\.webp"[^>]*>(?:<b class="label">[^<]*<\/b>)?<button class="belfy-px" type="button" aria-label="([^"]+)">/g)].map((m) => m.slice(1)));
  assert.deepEqual(Object.keys(labels), Object.keys(doing));
  for (const [name, label] of Object.entries(labels)) {
    assert.match(label, /^Belfy .+: tap to hear her hum$/);
    assert.match(label, doing[name], `${name}: ${label}`);
  }
  assert.equal(new Set(Object.values(labels)).size, 6, 'no two sound the same');
  assert.ok(table.some(([ev, sel, sound]) => ev === 'click' && sel === '.belfy-px' && sound === 'hum'));
});
