import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, js } from './source.mjs';

const form = html.match(/<form class="waitlist"[\s\S]*?<\/form>/)[0];
const text = (s) => s.replace(/<[^>]+>/g, '').replace(/&#39;/g, "'").replace(/\s+/g, ' ').trim();

test('John 2026-12-27, "put this in the privacy or terms area": the form has one short line, the mail promise is on the privacy page, and nothing is said twice', () => {
  assert.equal(text(form).match(/by joining/gi)?.length, 1);
  assert.doesNotMatch(text(form), /only email|email only|we email|unsubscribe|to leave/i, 'the mail promise lives on the privacy page, so cut it here');
  const privacy = text(readFileSync(new URL('../privacy.html', import.meta.url), 'utf8'));
  assert.equal(privacy.match(/we'll only email you about Belfy/gi)?.length, 1, 'the promise is made, and made once');
  assert.ok(!form.includes('next-steps'), 'a separate what happens next note repeats the privacy line; put new promises on the privacy page instead');
});

test('a good join answers with three steps and the first one already done', () => {
  assert.ok(js.includes("you're in! tap the time machine to see the day you joined."), 'the joined note says they are in and what to try next');
  assert.ok(!js.includes("You're on the list! Tap the little phone to see the day you joined."), 'the old one line thanks is gone');
});
