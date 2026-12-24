import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { html } from './source.mjs';

const at = (f) => new URL(`../${f}`, import.meta.url);
const gallery = html.match(/<dialog class="window photo gallery" id="updates"[\s\S]*?<\/dialog>/)?.[0] ?? '';
const updates = [...gallery.matchAll(/<article class="update">[\s\S]*?<\/article>/g)].map((m) => m[0]);
const CREDIT = 'Floor plan: Swiss Dwellings v3.0.0 by Matthias Standfest and others, Archilyse AG, CC BY 4.0. We changed the plan.';
const words = (text) => text.replace(/<[^>]+>/g, '').replace(/&#39;/g, "'").replace(/\s+/g, ' ').trim();

test('the updates window has an update, newest first, each with a title and its date', () => {
  assert.ok(updates.length >= 1, 'at least one update');
  const days = updates.map((u) => u.match(/<time datetime="(\d{4}-\d\d-\d\d)">/)[1]);
  assert.deepEqual(days, [...days].sort().reverse());
  for (const u of updates) assert.ok(words(u.match(/<h3 id="[\w-]+">[\s\S]*?<\/h3>/)[0]).length > 0);
});

test('John 2026-12-23: the first update says his words, with both credit links, and nobody has to press play to read them', () => {
  const u = updates.find((each) => each.includes('datetime="2026-12-23"')) ?? '';
  for (const line of [
    'Meet Belfy, a floating seal companion.',
    'The line of light shows what her nose sensor tells her, moment by moment. When something gets close, it turns warm orange.',
    "This is our simulator, shown at 3 times the speed. The real Belfy hasn't flown yet.",
    CREDIT,
  ]) assert.ok(words(u).includes(line), line);
  for (const link of ['https://zenodo.org/records/7788422', 'https://creativecommons.org/licenses/by/4.0/']) assert.ok(u.includes(`href="${link}"`), link);
});

test('the first update tells the flights as they went: how many, every bump, the sensor she lacks, how this one was picked, and the video name says the counts too', () => {
  const u = updates.find((each) => each.includes('datetime="2026-12-23"')) ?? '';
  const { nose, both } = JSON.parse(readFileSync(at('../sim/runs/real_body/beam_film/table.json'), 'utf8'));
  const all = [...nose.rows, ...both.rows];
  assert.deepEqual([all.length, nose.rows.length, all.filter((r) => r.hard_hits).length], [40, 20, 1]);
  assert.ok(all.every((r) => r.soft_touches > 0));
  const safe = nose.rows.filter((r) => !r.hard_hits).sort((a, b) => b.floor_seen_m2 - a.floor_seen_m2);
  assert.equal(safe[0].seed, nose.picked);
  const counts = "We flew 40 practice flights in one home. Every flight had soft bumps, and one also had a hard hit. Half used a second sensor she doesn't have yet.";
  assert.ok(words(u).includes(counts), counts);
  assert.ok(words(u.match(/<video[^>]*aria-label="([^"]*)"/)[1]).includes(counts), 'the video name says it too');
  for (const line of ['Of the 20 flights with one sensor, this one saw the most floor without a hard hit, so we picked it.', 'Its pretend sensor is simpler than our newest.']) assert.ok(words(u).includes(line), line);
});

test('the floor plan credit sits right under the video, so a phone shows it without scrolling', () => {
  const u = updates.find((each) => each.includes('datetime="2026-12-23"')) ?? '';
  assert.ok(words(u.split('<div class="reel">')[1].split('</div>')[1]).startsWith(CREDIT));
});

test('the licences list thanks the people behind the floor plan, with both links', () => {
  const licences = html.match(/<details class="licences">[\s\S]*?<\/details>/)[0];
  assert.ok(words(licences).includes(CREDIT));
  for (const link of ['https://zenodo.org/records/7788422', 'https://creativecommons.org/licenses/by/4.0/']) assert.ok(licences.includes(`href="${link}"`), link);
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
