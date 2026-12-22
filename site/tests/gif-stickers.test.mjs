import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readdirSync } from 'node:fs';
import { html, css, js, sections } from './source.mjs';
import { declared } from './css.mjs';

const hero = sections().find((s) => s.cls === 'hero').html;
const stickers = [...hero.matchAll(/<button class="gif(?: drift)?"[^>]*>[\s\S]*?<\/button>/g)].map((m) => m[0]);
const NAMES = ['babyseal', 'harbor', 'sandseal', 'furpup', 'ribbonpup', 'spottedpup', 'hoodedpup', 'alarm'];
const SEALS = ['babyseal', 'harbor', 'sandseal', 'furpup', 'ribbonpup', 'spottedpup', 'hoodedpup'];
const CREDITS = {
  babyseal: ['Bebe Phoque de Weddell Baby Weddell Seal.gif', 'Ehquionest, snow by Nevit Dilmen', 'CC BY-SA 3.0', 'https://commons.wikimedia.org/wiki/File:Bebe_Phoque_de_Weddell_Baby_Weddell_Seal.gif', 'https://creativecommons.org/licenses/by-sa/3.0/'],
  harbor: ['Harbor seal 2024 10 19 03.webm', 'Alexis Lours', 'CC BY 4.0', 'https://commons.wikimedia.org/wiki/File:Harbor_seal_2024_10_19_03.webm', 'https://creativecommons.org/licenses/by/4.0/'],
  sandseal: ['Harbor seal 2024 10 19 01.webm', 'Alexis Lours', 'CC BY 4.0', 'https://commons.wikimedia.org/wiki/File:Harbor_seal_2024_10_19_01.webm', 'https://creativecommons.org/licenses/by/4.0/'],
  furpup: ['Fur Seal Pup Following Mom.webm', 'Katja Schulz', 'CC BY 2.0', 'https://commons.wikimedia.org/wiki/File:Fur_Seal_Pup_Following_Mom.webm', 'https://creativecommons.org/licenses/by/2.0/'],
  ribbonpup: ['Ribbon seal pup on the ice.jpg', 'NOAA', 'Public domain', 'https://commons.wikimedia.org/wiki/File:Ribbon_seal_pup_on_the_ice.jpg', 'https://creativecommons.org/publicdomain/mark/1.0/'],
  hoodedpup: ['Hooded seal crop.JPG', 'NOAA Fisheries', 'Public domain', 'https://commons.wikimedia.org/wiki/File:Hooded_seal_crop.JPG', 'https://creativecommons.org/publicdomain/mark/1.0/'],
  spottedpup: ['PhocaLarghaPup.jpg', 'Captain Budd Christman, NOAA', 'Public domain', 'https://commons.wikimedia.org/wiki/File:PhocaLarghaPup.jpg', 'https://creativecommons.org/publicdomain/mark/1.0/'],
  alarm: ['Alarm Clock GIF Animation High Res.gif', 'Amada44', 'CC BY-SA 3.0', 'https://commons.wikimedia.org/wiki/File:Alarm_Clock_GIF_Animation_High_Res.gif', 'https://creativecommons.org/licenses/by-sa/3.0/'],
};
const esc = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const nameOf = (button) => button.match(/data-video="gif\/(\w+)"/)?.[1];

test('John 2026-12-22: the hero has the eight stickers, all seals (three white pups) and the alarm clock', () => {
  assert.deepEqual(stickers.map(nameOf).sort(), [...NAMES].sort());
  assert.equal(stickers.filter((b) => SEALS.includes(nameOf(b))).length, SEALS.length);
});

test('a sticker is only the picture in a frame: no caption, no label, no file name, a short alt', () => {
  assert.equal(stickers.length, NAMES.length);
  for (const button of stickers) {
    const inner = button.replace(/^<button[^>]*>/, '').replace(/<\/button>$/, '');
    assert.match(inner, /^<img [^>]*>$/, 'one picture and nothing else inside the button');
    assert.doesNotMatch(button, /figcaption|<span|<p[ >]|title=/);
    const alt = inner.match(/\salt="([^"]+)"/)?.[1];
    assert.ok(alt && alt.length <= 20 && !/[.\d]|gif|webp/i.test(alt), `alt ${alt}`);
    assert.match(button, /^<button class="gif(?: drift)?" type="button" aria-label="/);
    assert.equal(button.match(/aria-label="([^"]+)"/)[1], `${alt} GIF`);
  }
});

test('each sticker shows its still first and keeps its two silent videos for the page to play after it loads', () => {
  assert.equal(stickers.length, NAMES.length);
  for (const button of stickers) {
    const name = nameOf(button);
    assert.match(button, new RegExp(`<img [^>]*src="gif/${name}\.webp"`));
    assert.match(button, /width="\d+" height="\d+"/);
    for (const kind of ['webp', 'webm', 'mp4']) assert.ok(existsSync(new URL(`../gif/${name}.${kind}`, import.meta.url)), `${name}.${kind}`);
  }
  assert.doesNotMatch(css + js, /gif\/\w+\.(gif|mp4|webm)/, 'only the page names a video file, so none can load before the page is up');
});

test('the gif folder holds the eight stickers as a still and two videos each, and nothing else', () => {
  const files = readdirSync(new URL('../gif/', import.meta.url)).sort();
  assert.deepEqual(files, NAMES.flatMap((n) => [`${n}.mp4`, `${n}.webm`, `${n}.webp`]).sort());
});

test('a finger swipe up or down on a sticker still scrolls the page, and a mouse sees a grab hand', () => {
  const rule = declared('.gifs .gif');
  assert.equal(rule['touch-action'], 'pan-y');
  assert.equal(rule.cursor, 'grab');
});

test('every gif is credited by name, artist and licence on the licences list', () => {
  const credits = html.match(/<details class="licences[\s\S]*?<\/details>/)[0];
  for (const [file, [title, artist, license, source, url]] of Object.entries(CREDITS)) {
    const entry = credits.match(new RegExp(`<a [^>]*href="${esc(source)}"[^>]*>${esc(title)}</a> by ${esc(artist)}, <a [^>]*href="${esc(url)}"[^>]*>${esc(license)}</a>`));
    assert.ok(entry, `${file} needs its name, artist and licence in the credits`);
  }
});
