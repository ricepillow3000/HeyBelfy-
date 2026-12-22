import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readdirSync } from 'node:fs';
import { html, css, js, sections, outsideMedia } from './source.mjs';
import { declared, rulesIn } from './css.mjs';

const hero = sections().find((s) => s.cls === 'hero').html;
const stickers = [...hero.matchAll(/<button class="gif(?: drift)?"[^>]*>[\s\S]*?<\/button>/g)].map((m) => m[0]);
const NAMES = ['babyseal', 'harbor', 'sandseal', 'furpup', 'nap', 'whiskers', 'kitty', 'alarm'];
const SEALS = ['babyseal', 'harbor', 'sandseal', 'furpup'];
const CREDITS = {
  babyseal: ['Bebe Phoque de Weddell Baby Weddell Seal.gif', 'Ehquionest, snow by Nevit Dilmen', 'CC BY-SA 3.0', 'https://commons.wikimedia.org/wiki/File:Bebe_Phoque_de_Weddell_Baby_Weddell_Seal.gif', 'https://creativecommons.org/licenses/by-sa/3.0/'],
  harbor: ['Harbor seal 2024 10 19 03.webm', 'Alexis Lours', 'CC BY 4.0', 'https://commons.wikimedia.org/wiki/File:Harbor_seal_2024_10_19_03.webm', 'https://creativecommons.org/licenses/by/4.0/'],
  sandseal: ['Harbor seal 2024 10 19 01.webm', 'Alexis Lours', 'CC BY 4.0', 'https://commons.wikimedia.org/wiki/File:Harbor_seal_2024_10_19_01.webm', 'https://creativecommons.org/licenses/by/4.0/'],
  furpup: ['Fur Seal Pup Following Mom.webm', 'Katja Schulz', 'CC BY 2.0', 'https://commons.wikimedia.org/wiki/File:Fur_Seal_Pup_Following_Mom.webm', 'https://creativecommons.org/licenses/by/2.0/'],
  nap: ['Sleeping-cat.gif', 'Stefan-Xp', 'CC BY-SA 3.0', 'https://commons.wikimedia.org/wiki/File:Sleeping-cat.gif', 'https://creativecommons.org/licenses/by-sa/3.0/'],
  whiskers: ['Sleepingcatwhiskertwitches.gif', 'Couch-scratching-cats', 'CC BY 2.5', 'https://commons.wikimedia.org/wiki/File:Sleepingcatwhiskertwitches.gif', 'https://creativecommons.org/licenses/by/2.5/'],
  kitty: ['Animatedkitty.gif', 'Miranda', 'CC BY-SA 3.0', 'https://commons.wikimedia.org/wiki/File:Animatedkitty.gif', 'https://creativecommons.org/licenses/by-sa/3.0/'],
  alarm: ['Alarm Clock GIF Animation High Res.gif', 'Amada44', 'CC BY-SA 3.0', 'https://commons.wikimedia.org/wiki/File:Alarm_Clock_GIF_Animation_High_Res.gif', 'https://creativecommons.org/licenses/by-sa/3.0/'],
};
const esc = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const nameOf = (button) => button.match(/data-video="gif\/(\w+)"/)?.[1];

test('the hero has the eight stickers, mostly seals with some cats and the alarm clock', () => {
  assert.deepEqual(stickers.map(nameOf).sort(), [...NAMES].sort());
  assert.equal(stickers.filter((b) => SEALS.includes(nameOf(b))).length, SEALS.length);
});

test('a small psst, tap anything note sits with the stickers, takes no taps, and is gone wherever the stickers hide or line up in a row', () => {
  assert.match(hero, /<div class="gifs">(?:<button class="gif(?: drift)?"[^>]*>[\s\S]*?<\/button>){8}<p class="psst">psst, tap anything<\/p><\/div>/, 'the last thing in the sticker layer, so the stickers keep their places');
  const note = declared('.psst');
  assert.equal(note.position, 'absolute');
  assert.equal(note['pointer-events'], 'none', 'a tap goes through it');
  const row = rulesIn(css.slice(css.indexOf('@media (max-width:37.49rem) and (max-height:43.99rem){'))).find((r) => r.sels.includes('.psst'));
  assert.equal(row?.decls.display, 'none', 'no note in the short phone sticker row');
  assert.equal(declared('.gifs', outsideMedia).display, 'none', 'and none where the stickers are hidden');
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
