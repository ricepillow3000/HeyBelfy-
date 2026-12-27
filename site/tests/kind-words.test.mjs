import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, js } from './source.mjs';

const worker = ['worker.js', 'email-check.js', 'email-link.js', 'google.js'].map((f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8')).join('');

const SERVER = "Hmm, that didn't go through. Try again in a minute? It's fine to send it twice.";
const BAD = "Hmm, that email doesn't look quite right. Is the @ or the dot missing?";
const BUSY = "Whoa, that's a lot of tries in a row. Your email didn't save, so give it a minute and try again.";
const SHARE = "A tiny seal who cheers you on and hums back when you say hi. She's not out yet, so join the list and you'll hear first.";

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

test('the share text and the Google text are the new line', () => {
  assert.ok(html.includes(`<meta name="description" content="${SHARE}">`));
  assert.ok(html.includes(`<meta property="og:description" content="${SHARE}">`));
  assert.ok(!html.includes('building in public'));
});

test('the start menu says john\'s note like the nav does', () => {
  assert.ok(!html.includes('notes from John'));
  const menu = html.match(/<div class="start-menu" id="start-menu"[\s\S]*?<\/ul>/)[0];
  assert.ok(menu.includes("john's note</a>"));
});
