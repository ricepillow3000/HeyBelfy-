import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, js } from './source.mjs';

const BED = 'you\'d have to find her to stop it';
const DESK = 'she\'d nudge you to take a break';

test('the bedroom and desk lines say what she would really do: she turns off your alarm (John 2026-12-30), and she checks in then does her own thing', () => {
  assert.match(html, new RegExp(`<h3 id="alarm-title">${BED}</h3>`));
  assert.match(html, new RegExp(`<h3 id="desk-title">${DESK}</h3>`));
  assert.doesNotMatch(html.slice(html.indexOf('id="meet"')), /hums you awake|keeps you company/);
});

test('John 2026-12-23: each small Belfy has her own label that says what she is doing in that room, and a tap gives her a squish like the label says (2026-12-24: the seals are silent)', () => {
  const doing = { bad: /saying hi to duncan/, bed: /hiding/, desk: /nudging/, door: /saying hi/, shelf: /up/ };
  const labels = Object.fromEntries([...html.matchAll(/src="img\/place-(\w+)\.webp"[^>]*>(?:<img class="person"[^>]*>)?(?:<img class="fish"[^>]*>)?<button class="belfy-px" type="button" aria-label="([^"]+)">/g)].map((m) => m.slice(1)));
  assert.deepEqual(Object.keys(labels), Object.keys(doing));
  for (const [name, label] of Object.entries(labels)) {
    assert.match(label, /^Belfy .+: tap to give her a squish$/);
    assert.match(label, doing[name], `${name}: ${label}`);
  }
  assert.equal(new Set(Object.values(labels)).size, 5, 'no two sound the same');
  assert.match(js, /closest\('\.belfy-px'\);\n\s*if \(px\) \{\n\s*pulse\(px, 'squish', 'squish'\)/);
});
