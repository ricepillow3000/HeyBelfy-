import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { html } from './source.mjs';
import { boot, node } from './boot.mjs';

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

test('John 2026-12-26: two tabs keep it tidy, the real robot first and the simulator behind it, and only one shows at a time', () => {
  const tabs = [...gallery.matchAll(/<button class="bevel note-tab" type="button" role="tab" id="tab-([\w-]+)" aria-controls="([\w-]+)" aria-selected="(true|false)"[^>]*>([^<]+)</g)].map((m) => m.slice(1));
  assert.deepEqual(tabs, [['robot', 'update-robot', 'true', 'the robot'], ['sim', 'update-sim', 'false', 'the simulator']]);
  assert.match(gallery, /id="update-robot" role="tabpanel" aria-labelledby="tab-robot">/);
  assert.match(gallery, /id="update-sim" role="tabpanel" aria-labelledby="tab-sim" hidden>/);
  assert.equal(updates.length, 2);
  assert.doesNotMatch(gallery, /2026-12-23/);
});

test('the robot photo always opens the robot video, even after someone looked at the simulator', () => {
  const panels = { robot: node({ parentElement: {}, hidden: false }), sim: node({ parentElement: {}, hidden: true }) };
  const tabs = ['robot', 'sim'].map((name) => {
    const attrs = { 'aria-controls': name };
    return node({ attrs, getAttribute: (k) => attrs[k], setAttribute(k, v) { attrs[k] = v; } });
  });
  const list = node({ querySelectorAll: () => tabs });
  const win = node({ open: true, contains: (el) => el === list });
  boot({ pieces: { '#updates': win, '#robot': panels.robot, '#sim': panels.sim }, lists: { '[role="tablist"]': [list] } });
  const shown = () => [tabs.map((t) => t.attrs['aria-selected']), tabs.map((t) => t.tabIndex), panels.robot.hidden, panels.sim.hidden];
  tabs[1].fire('click');
  assert.deepEqual(shown(), [['false', 'true'], [-1, 0], true, false]);
  win.fire('close');
  assert.deepEqual(shown(), [['true', 'false'], [0, -1], false, true]);
});

test('John 2026-12-26: each update stays short and casual, and says what she can\'t do yet', () => {
  const [robot, sim] = updates;
  for (const u of updates) {
    const said = words(u.replace(/<p class="caption">[\s\S]*?<\/p>/g, '').replace(/<div class="reel[\s\S]*?<\/div>/, ''));
    assert.ok(said.split(' ').length <= 51, `${said.split(' ').length} words: ${said}`);
  }
  for (const line of ['our first steps', "The real Belfy so far, on our kitchen counter.", "She can't float yet."]) assert.ok(words(robot).includes(line), line);
  for (const line of ["Our simulator, sped up. The real Belfy hasn't flown yet.", "Her real laser can't reach this far, and her battery is a guess.", CREDIT]) assert.ok(words(sim).includes(line), line);
  assert.match(words(sim.match(/<video[^>]*aria-label="([^"]*)"/)[1]), /simulator[\s\S]*The real Belfy hasn't flown yet\.$/);
  for (const link of ['https://zenodo.org/records/7788422', 'https://creativecommons.org/licenses/by/4.0/']) assert.ok(sim.includes(`href="${link}"`), link);
});

test('the mood score beside the simulator video is the one in the saved day, with the weaker score of all 20 days next to it', () => {
  const day = JSON.parse(readFileSync(at('../sim/runs/home_day/film_day/a10018.json'), 'utf8'));
  const looks = day.events.filter((e) => e.what === 'look');
  const right = looks.filter((e) => e.data.right).length;
  const [, all, , seen] = readFileSync(at('../sim/runs/home_day/film_day/all_20_days.txt'), 'utf8').match(/All 20 days: (\d+) faces read right, (\d+) read wrong, 0 not read, out of (\d+) looks/);
  assert.ok(words(updates[1]).includes(`We picked a good day and set the moods: she read ${right} of ${looks.length} right. Over 20 days it was ${all} of ${seen}.`));
});

test('the floor plan credit sits right under the video, so a phone shows it without scrolling', () => {
  const u = updates.find((each) => each.includes('Swiss Dwellings')) ?? '';
  assert.ok(words(u.split('<div class="reel">')[1].split('</div>')[1]).startsWith(CREDIT));
});

test('the licences list thanks the people behind the floor plan, with both links', () => {
  const licences = html.match(/<details class="licences">[\s\S]*?<\/details>/)[0];
  assert.ok(words(licences).includes(CREDIT));
  for (const link of ['https://zenodo.org/records/7788422', 'https://creativecommons.org/licenses/by/4.0/']) assert.ok(licences.includes(`href="${link}"`), link);
});

test('John 2026-12-26: the robot video has sound and the simulator is silent. The simulator has a wide and a tall video, the robot was filmed on a phone so it has a tall one, and each starts before it is all here, under 1.5 MB, with a still under 120 KB, and the page itself asks for none of them', () => {
  assert.ok(updates.length >= 1);
  assert.doesNotMatch(gallery, /<video[^>]*\s(src|poster|autoplay)\b/);
  for (const u of updates) {
    const film = u.match(/<video [^>]*data-film="(updates\/[\w-]+)"/)[1];
    const only = u.match(/data-cut="(\w+)"/)?.[1];
    assert.equal(/<video [^>]*\smuted\b/.test(u), !only, 'only the simulator video is muted');
    for (const cut of only ? [only] : ['wide', 'tall']) {
      assert.ok(existsSync(at(`${film}-${cut}.webp`)) && statSync(at(`${film}-${cut}.webp`)).size < 120_000, `${film}-${cut}.webp`);
      const video = readFileSync(at(`${film}-${cut}.mp4`));
      assert.ok(video.length < 1_500_000, `${film}-${cut}.mp4 is ${video.length} bytes`);
      const text = video.toString('latin1');
      assert.ok(text.indexOf('moov') < text.indexOf('mdat'), 'the start of the file holds the map, so it can play early');
      assert.equal(/mp4a/.test(text), Boolean(only), 'only the robot video has sound inside');
    }
  }
});
