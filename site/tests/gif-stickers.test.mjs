import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { html, css, js, sections } from './source.mjs';
import { declared } from './css.mjs';

const sheet = sections().find((s) => s.cls === 'meet').html.match(/<article class="tile tile-stickers[\s\S]*?<\/article>/)[0];
const stickers = [...sheet.matchAll(/<button class="gif"[^>]*>[\s\S]*?<\/button>/g)].map((m) => m[0]);
const NAMES = ['babyseal', 'harbor', 'sandseal', 'furpup', 'ribbonpup', 'spottedpup', 'hoodedpup', 'swimseal', 'alarm'];
const SEALS = ['babyseal', 'harbor', 'sandseal', 'furpup', 'ribbonpup', 'spottedpup', 'hoodedpup', 'swimseal'];
const CREDITS = {
  babyseal: ['Bebe Phoque de Weddell Baby Weddell Seal.gif', 'Ehquionest, snow by Nevit Dilmen', 'CC BY-SA 3.0', 'https://commons.wikimedia.org/wiki/File:Bebe_Phoque_de_Weddell_Baby_Weddell_Seal.gif', 'https://creativecommons.org/licenses/by-sa/3.0/'],
  harbor: ['Harbor seal 2024 10 19 03.webm', 'Alexis Lours', 'CC BY 4.0', 'https://commons.wikimedia.org/wiki/File:Harbor_seal_2024_10_19_03.webm', 'https://creativecommons.org/licenses/by/4.0/'],
  sandseal: ['Harbor seal 2024 10 19 01.webm', 'Alexis Lours', 'CC BY 4.0', 'https://commons.wikimedia.org/wiki/File:Harbor_seal_2024_10_19_01.webm', 'https://creativecommons.org/licenses/by/4.0/'],
  furpup: ['Fur Seal Pup Following Mom.webm', 'Katja Schulz', 'CC BY 2.0', 'https://commons.wikimedia.org/wiki/File:Fur_Seal_Pup_Following_Mom.webm', 'https://creativecommons.org/licenses/by/2.0/'],
  ribbonpup: ['Ribbon seal pup on the ice.jpg', 'NOAA', 'Public domain', 'https://commons.wikimedia.org/wiki/File:Ribbon_seal_pup_on_the_ice.jpg', 'https://creativecommons.org/publicdomain/mark/1.0/'],
  hoodedpup: ['Hooded seal crop.JPG', 'NOAA Fisheries', 'Public domain', 'https://commons.wikimedia.org/wiki/File:Hooded_seal_crop.JPG', 'https://creativecommons.org/publicdomain/mark/1.0/'],
  spottedpup: ['PhocaLarghaPup.jpg', 'Captain Budd Christman, NOAA', 'Public domain', 'https://commons.wikimedia.org/wiki/File:PhocaLarghaPup.jpg', 'https://creativecommons.org/publicdomain/mark/1.0/'],
  swimseal: ['Harbor seal pops its head up out of the water.JPG', 'National Park Service', 'Public domain', 'https://commons.wikimedia.org/wiki/File:Harbor_seal_pops_its_head_up_out_of_the_water_(ed560c84-6a9c-4dd8-aad8-1b1abcf2d834).JPG', 'https://creativecommons.org/publicdomain/mark/1.0/'],
  alarm: ['Alarm Clock GIF Animation High Res.gif', 'Amada44', 'CC BY-SA 3.0', 'https://commons.wikimedia.org/wiki/File:Alarm_Clock_GIF_Animation_High_Res.gif', 'https://creativecommons.org/licenses/by-sa/3.0/'],
};
const esc = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const files = (name) => (name === 'alarm' ? ['alarm-moves.webp', 'alarm.webp'] : ['mp4', 'webm', 'webp'].map((kind) => `${name}.${kind}`));
const nameOf = (button) => button.match(/data-(?:video|moves)="gif\/(\w+)/)?.[1];

test('John 2026-12-27: the stickers window has the nine stickers, all seals (three white pups and a swimming one) and the alarm clock', () => {
  assert.deepEqual(stickers.map(nameOf).sort(), [...NAMES].sort());
  assert.equal(stickers.filter((b) => SEALS.includes(nameOf(b))).length, SEALS.length);
});

test('a sticker is only the picture: no caption, no label, no file name, a short alt', () => {
  assert.equal(stickers.length, NAMES.length);
  for (const button of stickers) {
    const inner = button.replace(/^<button[^>]*>/, '').replace(/<\/button>$/, '');
    assert.match(inner, /^<img [^>]*>$/, 'one picture and nothing else inside the button');
    assert.doesNotMatch(button, /figcaption|<span|<p[ >]|title=/);
    const alt = inner.match(/\salt="([^"]+)"/)?.[1];
    assert.ok(alt && alt.length <= 20 && !/[.\d]|gif|webp/i.test(alt), `alt ${alt}`);
    assert.match(button, /^<button class="gif" type="button" aria-label="/);
    assert.equal(button.match(/aria-label="([^"]+)"/)[1], `${alt} GIF`);
  }
});

test('John 2026-12-27: no sticker has a dotted frame, only the picture', () => {
  const rule = declared('.gif');
  assert.deepEqual([rule.border, rule.padding, rule.background], ['0', '0', 'none']);
  const rules = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].filter((m) => /\.gif\b|\.sheet\b/.test(m[1]));
  assert.ok(rules.length > 1);
  for (const [, sel, body] of rules) assert.doesNotMatch(body, /dotted|dashed/, sel);
});

test('each sticker shows its still first and keeps its silent videos, or the alarm its see-through picture, for the page to play after it loads', () => {
  assert.equal(stickers.length, NAMES.length);
  for (const button of stickers) {
    const name = nameOf(button);
    assert.match(button, new RegExp(`<img [^>]*src="gif/${name}\.webp"`));
    assert.match(button, /width="\d+" height="\d+"/);
    for (const file of files(name)) assert.ok(existsSync(new URL(`../gif/${file}`, import.meta.url)), file);
  }
  assert.doesNotMatch(css + js, /gif\/\w+\.(gif|mp4|webm)/, 'only the page names a video file, so none can load before the page is up');
});

test('a playing sticker paints its clip on a canvas with the player hidden, because one video on screen drops the page to 30 frames a second and a tap near it answers late', () => {
  const roll = js.slice(js.indexOf('const film ='), js.indexOf("still.addEventListener('change', roll)"));
  assert.match(roll, /requestVideoFrameCallback/);
  assert.match(roll, /video\.hidden = true/);
  assert.match(css, /\.gif video:not\(\[hidden\]\),/);
});

test('the gif folder holds the nine stickers as a still and two videos each, the alarm as a still and one moving picture, and nothing else', () => {
  assert.deepEqual(readdirSync(new URL('../gif/', import.meta.url)).sort(), NAMES.flatMap(files).sort());
});

test('John 2026-12-23: stickers stay put in their window and hop when tapped, so a finger swipe on one scrolls the page as usual and a mouse sees the pointing hand, not a grab hand', () => {
  const rule = declared('.gif');
  assert.equal(rule['touch-action'], undefined, 'nothing holds the finger back');
  assert.equal(rule.cursor, undefined, 'it keeps the hand every button has');
  assert.match(declared('button').cursor, /pointer$/);
  assert.doesNotMatch(js.match(/const PIECES = '([^']+)'/)[1], /\.gif/, 'a sticker cannot be dragged');
});

test('John 2026-12-27, "fix the alarm": the moving alarm is see-through with no white box, and changes at most 5 times a second, so it cannot flash more than 3 times a second', () => {
  assert.equal(stickers.find((b) => nameOf(b) === 'alarm').match(/data-moves="([^"]+)"/)?.[1], 'gif/alarm-moves.webp');
  const bytes = readFileSync(new URL('../gif/alarm-moves.webp', import.meta.url));
  const waits = [];
  let clear = false;
  for (let at = 12; at < bytes.length; at += 8 + bytes.readUInt32LE(at + 4) + (bytes.readUInt32LE(at + 4) % 2)) {
    const kind = bytes.toString('latin1', at, at + 4);
    if (kind === 'VP8X') clear = (bytes[at + 8] & 0x10) > 0;
    if (kind === 'ANMF') waits.push(bytes.readUIntLE(at + 20, 3));
  }
  assert.ok(clear, 'it can be see-through');
  assert.ok(waits.length > 20 && waits.every((ms) => ms >= 200), waits.join());
  assert.ok(bytes.length < 150000, `${bytes.length} bytes`);
});

test('every gif is credited by name, artist and licence on the licences list', () => {
  const credits = html.match(/<details class="licences[\s\S]*?<\/details>/)[0];
  assert.deepEqual(Object.keys(CREDITS).sort(), [...NAMES].sort());
  for (const [file, [title, artist, license, source, url]] of Object.entries(CREDITS)) {
    const entry = credits.match(new RegExp(`<a [^>]*href="${esc(source)}"[^>]*>${esc(title)}</a> by ${esc(artist)}, <a [^>]*href="${esc(url)}"[^>]*>${esc(license)}</a>`));
    assert.ok(entry, `${file} needs its name, artist and licence in the credits`);
  }
});
