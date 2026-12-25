import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, js } from './source.mjs';
import { table } from '../sound.js';
import { boot } from './boot.mjs';

test('see the alarm is a plain link to the alarm card, so the browser scrolls the whole card into view and the page script then moves focus to its heading', () => {
  assert.match(html, /class="see-alarm" href="#alarm"/);
  assert.match(html, /<article class="tile tile-alarm tile-wide reveal" id="alarm" aria-labelledby="alarm-title">/);
  assert.doesNotMatch(js, /see-alarm/, 'no click handler that changes the page height after the scroll has begun');
  assert.match(js, /a\[href\^="#"\]/, 'one handler for every in-page link');
});

test('the sound table has a row for every kept button and none for pieces that are gone or for the silent seals', () => {
  const sels = table.map(([, sel]) => sel).join(' ');
  for (const gone of ['.ticker-pause', '.pet', '.secret', '.ocean', 'input[role=switch]', '.song', '.win-logo', '.belfy-px', '.px-seal', '.gif', '.stick']) assert.ok(!sels.includes(gone), `${gone} still has a sound row`);
  for (const kept of ['.speaker', '.start', '.ring-btn', '.time-machine', '.tile .bevel', '.mountain']) assert.ok(sels.includes(kept), `${kept} lost its sound`);
});

test('the ring button rings the alarm scene once, with no sound bars left to jump', () => {
  assert.match(js, /pulse\(scene, 'ringing'\)/);
  assert.match(js, /const scene = document\.querySelector\('\.ring-scene'\)/);
  assert.doesNotMatch(js, /\.live\.bars/);
});

test('every join form is wired: both submit, both show their own note', () => {
  const env = boot({ fetch: async () => ({ ok: true, json: async () => ({ message: 'ok' }) }) });
  assert.equal(env.form.heard.submit?.length, 1);
  assert.match(js, /for \(const form of document\.querySelectorAll\('\.waitlist'\)\)/);
  assert.match(js, /form\.querySelector\('\.form-note'\)/);
});

test('the mood readout follows Belfy: curious while the pointer is on her, worried while she is held, glad right after you join, happy otherwise', () => {
  assert.match(js, /const word = awake \? 'awake' : glad \? 'glad' : flags\.down && \(pout \|\| !model\) \? 'worried' : flags\.hover \|\| flags\.down \? 'curious' : 'happy'/);
  assert.match(js, /mood\.textContent = word/);
});
