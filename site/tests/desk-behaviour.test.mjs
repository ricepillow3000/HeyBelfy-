import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const js = read('app.js');
const windows = [...html.matchAll(/<(section|figure|div|footer)[^>]*class="window\b[^"]*"[\s\S]*?<\/\1>/g)].map((m) => m[0]);

test('the mission is John\'s own letter in a window titled notes, plain with no highlight, and no slogan window beside it', () => {
  const notes = windows.find((w) => /window-name[^>]*>notes</.test(w));
  assert.ok(notes, 'the letter is a window titled notes');
  assert.equal((notes.match(/<mark>/g) || []).length, 0, 'no highlight');
  assert.equal(windows.filter((w) => /window-name[^>]*>notes\.txt</.test(w)).length, 0, 'the slogan window is gone');
  assert.doesNotMatch(html, /small nudges/i);
});

test('the matterhorn drags with the left button and stays on the screen', () => {
  assert.match(js, /pointerdown/, 'drag windows with pointer events');
  assert.match(js, /button\s*!==?\s*0/, 'only the left mouse button drags');
  for (const ev of ['pointermove', 'pointerup', 'pointercancel']) {
    assert.ok(js.includes(`removeEventListener('${ev}'`),`remove the ${ev} listener when a drag ends, so none pile up`);
  }
  assert.match(js, /Math\.min\([\s\S]*Math\.max\(/, 'keep a dragged window on the screen (clamp it)');
});

test('page styles never reach into the Belfy logo', () => {
  const logo = html.match(/<span class="logo-body">\s*(<svg[\s\S]*?<\/svg>)/)?.[1] ?? '';
  assert.ok(logo.length > 1000, 'the logo svg is found');
  const logoClasses = [...new Set([...logo.matchAll(/class="([^"]+)"/g)].flatMap((c) => c[1].split(/\s+/)))];
  assert.ok(logoClasses.length > 0, 'the logo has classes to protect');
  for (const c of logoClasses) {
    assert.doesNotMatch(css, new RegExp(`\\.${c}(?![\\w-])`),`style.css styles .${c}, a class inside the logo: rename the page class so the logo looks the same everywhere`);
  }
});
