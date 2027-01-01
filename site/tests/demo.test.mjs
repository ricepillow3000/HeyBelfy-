import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, js } from './source.mjs';
import { table } from '../sound.js';
import { boot } from './boot.mjs';
import { visit } from './alarm-room.mjs';

test('see how it works is a plain link to the fix, so the browser scrolls the window into view and the page script then moves focus there', () => {
  assert.match(html, /class="see-how" href="#fix"/);
  assert.match(html, /<article class="tile tile-alarm tile-wide reveal" id="alarm" aria-labelledby="alarm-title">/);
  assert.doesNotMatch(js, /see-how/, 'no click handler that changes the page height after the scroll has begun');
  assert.match(js, /a\[href\^="#"\]/, 'one handler for every in-page link');
});

test('the sound table has a row for every kept button and none for pieces that are gone, for the silent seals or for the alarm, whose phone rings by itself (John 2026-12-30)', () => {
  const sels = table.map(([, sel]) => sel).join(' ');
  for (const gone of ['.ticker-pause', '.pet', '.secret', '.ocean', 'input[role=switch]', '.song', '.win-logo', '.belfy-px', '.px-seal', '.gif', '.stick', '.mountain', '.ring-btn', '.alarm-phone']) assert.ok(!sels.includes(gone), `${gone} still has a sound row`);
  for (const kept of ['.speaker', '.start', '.time-machine', '.toy']) assert.ok(sels.includes(kept), `${kept} lost its sound`);
});

test('John 2026-12-30: the ring button rings the alarm scene until she is found, with one ring however often you press, and no sound bars left to jump', () => {
  const v = visit();
  for (let i = 0; i < 5; i++) v.press('ring');
  assert.deepEqual([v.state, v.rings], ['ringing', 1]);
  v.press('belfy');
  assert.deepEqual([v.state, v.rings], ['found', 0]);
  assert.doesNotMatch(js, /\.live\.bars/);
});

test('every join form is wired: both submit, both show their own note', () => {
  const env = boot({ fetch: async () => ({ ok: true, json: async () => ({ message: 'ok' }) }) });
  assert.equal(env.form.heard.submit?.length, 1);
  assert.match(js, /for \(const form of document\.querySelectorAll\('\.waitlist'\)\)/);
  assert.match(js, /form\.querySelector\('\.form-note'\)/);
});

test('the mood readout follows Belfy: curious while the pointer is on her, worried while she is held, glad right after you join, happy otherwise', () => {
  assert.match(js, /const word = awake \? 'awake' : glad \? 'glad' : flags\.down \? 'worried' : flags\.hover \? 'curious' : 'happy'/);
  assert.match(js, /mood\.textContent = word/);
});
