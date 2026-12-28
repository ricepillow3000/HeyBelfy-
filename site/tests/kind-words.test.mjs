import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, js } from './source.mjs';

const worker = ['worker.js', 'email-check.js', 'email-link.js', 'google.js'].map((f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8')).join('');

const SERVER = "Hmm, that didn't go through. Try again in a minute? It's fine to send it twice.";
const BAD = "Hmm, that email doesn't look quite right. Is the @ or the dot missing?";
const BUSY = "Whoa, that's a lot of tries in a row. Your email didn't save, so give it a minute and try again.";
const SHARE = "On bad days, it's easy to pull away from the people you love. Belfy is a robot, not an app. She\'ll float around your home on her own and learn what cheers you up. When a friend misses you, they'll send Belfy a fish emoji, and she\'ll come say hi to you. She's not for sale yet. Join and we'll email you.";

test('a failed send never claims the email did not save, since it may have, and says sending twice is fine', () => {
  assert.equal(js.split(SERVER).length - 1, 2, 'both failure paths in app.js');
  assert.ok(!js.includes('Something went wrong'));
  assert.ok(!js.includes("on us. Your email didn't save"), 'a dropped connection can happen after the save');
});

test('the bad email message tells them what to look for, in app.js and the worker', () => {
  assert.ok(js.includes(BAD));
  assert.ok(worker.includes(BAD), 'the no-JS path matches');
  assert.ok(!js.includes('does not look right') && !worker.includes('does not look right'));
});

test('the too-many-tries message is about one visitor, not a crowd', () => {
  assert.ok(js.includes(BUSY));
  assert.ok(worker.includes(BUSY));
  assert.doesNotMatch(js + worker, /sign-ups/i);
});

test('John 2026-12-27: the share text and the Google text are the welcome sentence, word for word', () => {
  assert.equal(html.match(/<p class="lede">([\s\S]*?)<\/p>/)[1].replace(/<\/?(?:span|strong)[^>]*>/g, ''), SHARE);
  assert.ok(html.includes(`<meta name="description" content="${SHARE}">`));
  assert.ok(html.includes(`<meta property="og:description" content="${SHARE}">`));
  assert.ok(!html.includes('building in public'));
});

test('the notes are never called notes from John: the nav and the desk say our notes, and the start menu says notes, once, like the title bar it opens', () => {
  assert.ok(!html.includes('notes from John'));
  const menu = html.match(/<div class="start-menu" id="start-menu"[\s\S]*?<\/ul>/)[0];
  assert.equal(html.match(/<nav class="nav-links"[\s\S]*?<\/nav>/)[0].split('<a href="#founder">our notes</a>').length, 2);
  assert.match(html.match(/<nav class="desk-icons"[\s\S]*?<\/nav>/)[0], /<span>our notes<\/span>/);
  const rows = [...menu.matchAll(/<a\b[^>]*>([\s\S]*?)<\/a>/g)].map((m) => m[1].replace(/<[^>]+>/g, ''));
  assert.equal(rows.length, 8);
  assert.deepEqual(rows.filter((row) => /note/i.test(row)), ['notes']);
  assert.match(menu, /<a class="task" href="#notes"><img src="img\/menu-notes\.svg" width="24" height="24" alt="" decoding="async"><span><u>n<\/u>otes<\/span><\/a>/, 'John 2026-12-27: a flat row with its small icon, like the menu he sent');
  assert.match(html, /id="notes"><span class="window-name">notes<\/span>/);
});
