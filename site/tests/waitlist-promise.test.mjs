import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, js } from './source.mjs';

const form = html.match(/<form class="waitlist"[\s\S]*?<\/form>/)[0];
const text = (s) => s.replace(/<[^>]+>/g, '').replace(/&#39;/g, "'").replace(/\s+/g, ' ').trim();

test('the form says the mail promise once, so the small print never repeats itself and the phone page stays short', () => {
  assert.equal(text(form).match(/only email|email only|we email/gi)?.length, 1, 'keep the mail promise in the privacy line only, and cut any second note that says it again');
  assert.ok(!form.includes('next-steps'), 'a separate what happens next note repeats the privacy line; put new promises in the privacy line instead');
});

test('a good join answers with three steps and the first one already done', () => {
  assert.ok(js.includes("you're in. 1. joined. 2. news only. 3. tap the time machine."), 'the joined note counts off the steps');
  assert.ok(!js.includes("You're on the list! Tap the little phone to see the day you joined."), 'the old one line thanks is gone');
});
