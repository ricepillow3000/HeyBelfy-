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

test('John 2026-12-25: the whole house video took the old one out, and its words sit beside it with both credit links', () => {
  assert.equal(updates.length, 1);
  const [u] = updates;
  assert.match(u, /datetime="2026-12-24"/);
  assert.doesNotMatch(html, /2026-12-23-|updates\/2026-12-23/);
  for (const line of [
    "This is our simulator, sped up, with the charging cut out. The real Belfy hasn't flown yet.",
    "Her real laser can't reach this far. The thin lines and her eyes are only in the simulator.",
    'We set the moods ahead of time, and her battery is a guess.',
    CREDIT,
  ]) assert.ok(words(u).includes(line), line);
  assert.match(words(u.match(/<video[^>]*aria-label="([^"]*)"/)[1]), /simulator[\s\S]*The real Belfy hasn't flown yet\.$/, 'the video name says it too');
  for (const link of ['https://zenodo.org/records/7788422', 'https://creativecommons.org/licenses/by/4.0/']) assert.ok(u.includes(`href="${link}"`), link);
});

test('the mood score beside the video is the one in the saved day, with the weaker score of all 20 days next to it', () => {
  const day = JSON.parse(readFileSync(at('../sim/runs/home_day/film_day/a10018.json'), 'utf8'));
  const looks = day.events.filter((e) => e.what === 'look');
  const right = looks.filter((e) => e.data.right).length;
  const [, all, , seen] = readFileSync(at('../sim/runs/home_day/film_day/all_20_days.txt'), 'utf8').match(/All 20 days: (\d+) faces read right, (\d+) read wrong, 0 not read, out of (\d+) looks/);
  assert.ok(words(updates[0]).includes(`We picked a good day: she read ${right} of ${looks.length} moods right. Over 20 days it was ${all} of ${seen}.`));
});

test('the floor plan credit sits right under the video, so a phone shows it without scrolling', () => {
  const u = updates[0];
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
