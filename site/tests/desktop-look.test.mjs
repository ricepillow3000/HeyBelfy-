import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const js = read('app.js');
const windows = [...html.matchAll(/<(section|figure|div)[^>]*class="window\b[^"]*"[\s\S]*?<\/\1>/g)].map((m) => m[0]);

test('the page looks like a little desktop: dotted background', () => {
  assert.match(css, /body\s*\{[^}]*background-image:\s*url\("data:image\/svg\+xml[^"]*circle/, 'give body a dot grid made from a tiny svg circle');
});

test('content sits in floating windows with three dots and a file name', () => {
  assert.ok(windows.length >= 5, `need at least 5 windows (logo, notes, settings, alarm, join), found ${windows.length}`);
  for (const w of windows) {
    assert.match(w, /class="window-bar"[\s\S]*?(<i aria-hidden="true"><\/i>\s*){3}/, 'each window bar starts with 3 dots');
    assert.match(w, /class="window-name"[^>]*>[a-z0-9-]+\.[a-z]+</, 'each window bar shows a lowercase file name like notes.txt');
  }
});

test('the Belfy logo floats in its own window, with the concept line under it', () => {
  const logoWin = windows.find((w) => w.includes('win-logo'));
  assert.ok(logoWin, 'put the logo inside a window');
  assert.match(logoWin, /Concept:\s*we(’|')re building her in public/);
});

test('the mission is a notes letter with one highlight', () => {
  const notes = windows.find((w) => /window-name[^>]*>notes\.txt</.test(w));
  assert.ok(notes, 'add a notes.txt window');
  assert.match(notes, /small nudges that add up/i);
  assert.equal((notes.match(/<mark>/g) || []).length, 1, 'highlight exactly one line with <mark>');
});

test('the four ways are switches in one settings window', () => {
  const settings = windows.find((w) => /window-name[^>]*>settings\.app</.test(w));
  assert.ok(settings, 'add a settings.app window');
  const switches = settings.match(/<input[^>]*type="checkbox"[^>]*role="switch"[^>]*>/g) || [];
  assert.equal(switches.length, 4, 'one switch each for comfort, study buddy, check-ins and routines');
  for (const w of [/comfort/i, /study buddy/i, /check-ins/i, /routines/i]) assert.match(settings, w);
});

test('little faces float around as decoration only', () => {
  const faces = html.match(/<span class="deco"[^>]*>/g) || [];
  assert.ok(faces.length >= 3, 'add at least 3 little faces like ^ω^');
  for (const f of faces) assert.match(f, /aria-hidden="true"/, 'faces are decoration, hide them from screen readers');
});

test('only the join button is filled in (the one we want picked)', () => {
  assert.equal((html.match(/class="button button-main"/g) || []).length, 2, 'the hero join link and the form button are the filled ones');
  assert.match(html, /class="button button-soft"/, 'other buttons are the soft white kind');
});

test('windows can be dragged with a mouse, never on touch', () => {
  assert.match(js, /pointerdown/, 'drag windows with pointer events');
  assert.match(js, /pointerType\s*!==?\s*'mouse'/, 'only drag with a mouse, so phones scroll normally');
  assert.match(js, /position\s*!==?\s*'absolute'/, 'only drag windows that float (wide screens)');
  assert.match(js, /button\s*!==?\s*0/, 'only the left mouse button drags');
  for (const ev of ['pointermove', 'pointerup', 'pointercancel']) {
    assert.ok(js.includes(`removeEventListener('${ev}'`),`remove the ${ev} listener when a drag ends, so none pile up`);
  }
  assert.match(js, /Math\.min\([\s\S]*Math\.max\(/, 'keep a dragged window on the screen (clamp it)');
});

test('on a phone the windows stack and the faces hide', () => {
  assert.match(css, /\.deco\s*\{[^}]*display:\s*none/, 'hide the little faces by default (phones)');
  assert.match(css, /@media\s*\(min-width:\s*64rem\)[\s\S]*\.deco\s*\{[^}]*display:\s*block/, 'show the little faces on wide screens');
});

test('switches do not take on the email box size and border', () => {
  const sw = (css.match(/input\[role=switch\]\s*\{([^}]*)\}/) || [])[1] || '';
  for (const p of [/min-height:\s*0/, /padding:\s*0/, /border:\s*0/]) {
    assert.match(sw, p, 'the input rule gives every input a 3rem height, padding and a border: reset them on input[role=switch]');
  }
});

test('each switch says its own name to screen readers', () => {
  const names = [...html.matchAll(/<input[^>]*role="switch"[^>]*>/g)].map((m) => (m[0].match(/aria-label="([^"]+)"/) || [])[1]);
  assert.deepEqual(names, ['Comfort', 'Study buddy', 'Check-ins', 'Routines'], 'add aria-label with the way name on each switch');
});

test('page styles never reach into the Belfy logo', () => {
  const logoClasses = [...new Set([...html.matchAll(/<figure class="window float win-logo">[\s\S]*?(<svg[\s\S]*?<\/svg>)/g)].flatMap((m) => [...m[1].matchAll(/class="([^"]+)"/g)].flatMap((c) => c[1].split(/\s+/))))];
  for (const c of logoClasses) {
    assert.doesNotMatch(css, new RegExp(`\\.${c}(?![\\w-])`),`style.css styles .${c}, a class inside the logo: rename the page class so the logo looks the same everywhere`);
  }
});
