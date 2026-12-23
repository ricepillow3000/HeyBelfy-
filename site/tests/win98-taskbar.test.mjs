import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, blocks, offDesk } from './source.mjs';
import { declared } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const DESK = '@media (min-width:80rem) and (min-height:35rem)';
const desk = blocks(css, DESK).join('\n');
const bar = html.slice(html.indexOf('<nav class="taskbar"'), html.indexOf('</nav>', html.indexOf('<nav class="taskbar"')));
const px = (v) => (/rem$/.test(v) ? parseFloat(v) * 16 : parseFloat(v));

test('John 2026-12-22, "mimic the menu bar": on a laptop the taskbar is a thin Win98 bar, 30px or less, and the page still leaves room for it', () => {
  const tall = declared(':root', desk)['--bar'];
  assert.ok(tall && px(tall) <= 30, `the laptop bar is ${tall}`);
  assert.equal(declared('.taskbar').height, 'var(--bar)', 'the bar is as tall as the room the page leaves for it');
  assert.match(declared('body')['padding-bottom'], /var\(--bar\)/);
  assert.match(declared('html')['scroll-padding-bottom'], /var\(--bar\)/);
});

test('the laptop bar is one flat Belfy colour with ink words that read 4.5 to 1, and phones keep their bar', () => {
  const t = declared('.taskbar', desk);
  assert.equal(t.background, 'var(--icy)');
  assert.equal(t.color, 'var(--ink)');
  assert.ok(ratio(resolve('var(--ink)'), resolve('var(--icy)')) >= 4.5);
  assert.match(declared('.taskbar', offDesk).background, /^linear-gradient\(var\(--edge\) 50%,var\(--indigo\) 50%\)$/, 'phones keep the blue bar');
});

test('start and join become small square Win98 buttons on a laptop, still 24px to tap, with their words and jumps kept', () => {
  for (const sel of ['.taskbar>.start', '.taskbar>.join-now']) {
    const b = declared(sel, desk);
    assert.equal(b['border-radius'], '0', `${sel} is square`);
    assert.equal(b['box-shadow'], 'var(--btn)', `${sel} has the raised bevel`);
    assert.ok(px(b.height) >= 24 && px(b.height) <= 24, `${sel} is ${b.height}`);
  }
  assert.match(bar, /<button class="glossy start"[^>]*>[\s\S]*?<span>start<\/span><\/button>/);
  assert.match(bar, /<a class="glossy join-now" href="#email">[\s\S]*?join<\/a>/);
  assert.match(declared('.taskbar>.start .pill-shine', desk).background ?? '', /^url\("data:image\/svg\+xml,/, 'a tiny pixel seal sits before the word start');
});

test('a quick launch row of tiny pixel icons sits by start on a laptop, each a named link to a real part of the page', () => {
  const row = bar.match(/<span class="quick">([\s\S]*?)<\/span>/);
  assert.ok(row, 'the quick launch row is in the taskbar');
  const links = [...row[1].matchAll(/<a class="bevel" href="#([\w-]+)" aria-label="([^"]+)"><svg ([^>]*)>/g)];
  assert.deepEqual(links.map((m) => [m[1], m[2]]), [['meet', 'my room'], ['founder', "john's note"], ['email', 'join']]);
  for (const [, id, , attrs] of links) {
    assert.match(html, new RegExp(`id="${id}"`));
    assert.match(attrs, /width="16" height="16"/, 'a 16px icon');
    assert.match(attrs, /aria-hidden="true"/);
  }
  assert.equal(declared('.quick', offDesk).display, 'none', 'phones never see it');
  assert.equal(declared('.quick', desk).display, 'flex');
  assert.ok(px(declared('.taskbar .quick a', desk).width) >= 24, 'each icon is a 24px target');
});

test('the tray is a sunken Win98 box with small sans words', () => {
  assert.equal(declared('.tray')['box-shadow'], 'var(--bevel-in)', 'the one sunk edge');
  assert.equal(declared('.tray-clock', desk)['font-size'], '12px', 'small like Win98, never under the 12px floor');
});

test('desktop icons are 32px with no box behind the label: white words with a 1px ink edge, so they read on the desk', () => {
  const label = declared('.desk-icon span');
  assert.equal(label.background, undefined, 'no highlight box behind a resting label');
  assert.equal(label.color, 'var(--white)');
  assert.match(label['text-shadow'] ?? '', /1px 1px 0 var\(--ink\)/);
  assert.equal(declared('.desk-icon svg').width, '2rem');
  assert.equal(declared('.desk-icon svg').height, '2rem');
  assert.ok(px(declared('.desk-icons', desk)['grid-auto-rows'] ?? '0') >= 64, 'an even step between icons, like Win98');
});
