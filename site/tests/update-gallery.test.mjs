import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { html } from './source.mjs';

const at = (f) => new URL(`../${f}`, import.meta.url);
const gallery = html.match(/<dialog class="window photo gallery" id="updates"[\s\S]*?<\/dialog>/)?.[0] ?? '';
const updates = [...gallery.matchAll(/<article class="update">[\s\S]*?<\/article>/g)].map((m) => m[0]);
const words = (text) => text.replace(/<[^>]+>/g, '').replace(/&#39;/g, "'").replace(/\s+/g, ' ').trim();

test('the updates window has an update, newest first, each with a title and its date', () => {
  assert.ok(updates.length >= 1, 'at least one update');
  const days = updates.map((u) => u.match(/<time datetime="(\d{4}-\d\d-\d\d)">/)[1]);
  assert.deepEqual(days, [...days].sort().reverse());
  for (const u of updates) assert.ok(words(u.match(/<h3>[\s\S]*?<\/h3>/)[0]).length > 0);
});

test('John 2026-12-23: the first update says his words, with both credit links, and nobody has to press play to read them', () => {
  const u = updates.find((each) => each.includes('datetime="2026-12-23"')) ?? '';
  for (const line of [
    'Meet Belfy, a floating seal companion.',
    'The line of light shows what her nose sensor tells her, moment by moment. When something gets close, it turns warm orange.',
    "This is our simulator, shown at 3 times the speed. The real Belfy hasn't flown yet.",
    'Floor plan: Swiss Dwellings v3.0.0 by Archilyse AG, CC BY 4.0. We changed the plan.',
  ]) assert.ok(words(u).includes(line), line);
  for (const link of ['https://zenodo.org/records/7788422', 'https://creativecommons.org/licenses/by/4.0/']) assert.ok(u.includes(`href="${link}"`), link);
});

test('every update has a wide and a tall silent video that starts before it is all here, under 1.5 MB, with a still under 120 KB, and the page itself asks for none of them', () => {
  assert.ok(updates.length >= 1);
  assert.doesNotMatch(gallery, /<video[^>]*\s(src|poster|autoplay)\b/);
  for (const u of updates) {
    const film = u.match(/<video [^>]*data-film="(updates\/[\w-]+)"/)[1];
    for (const cut of ['wide', 'tall']) {
      assert.ok(existsSync(at(`${film}-${cut}.webp`)) && statSync(at(`${film}-${cut}.webp`)).size < 120_000, `${film}-${cut}.webp`);
      const video = readFileSync(at(`${film}-${cut}.mp4`));
      assert.ok(video.length < 1_500_000, `${film}-${cut}.mp4 is ${video.length} bytes`);
      const text = video.toString('latin1');
      assert.ok(text.indexOf('moov') < text.indexOf('mdat'), 'the start of the file holds the map, so it can play early');
      assert.doesNotMatch(text, /soun|mp4a/, 'no sound inside');
    }
  }
});
