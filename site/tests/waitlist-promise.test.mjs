import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, js, rule } from './source.mjs';

const form = html.match(/<form class="waitlist"[\s\S]*?<\/form>/)[0];
const text = (s) => s.replace(/<[^>]+>/g, '').replace(/&#39;/g, "'").replace(/\s+/g, ' ').trim();

test('the form says what happens next, right before the small print', () => {
  const next = form.match(/<p class="next-steps">[\s\S]*?<\/p>/);
  assert.ok(next, 'the hero form has a what happens next note');
  assert.equal(text(next[0]), "what happens next: 1) you're on the list right away. 2) we email only when she learns something new, a few times a year. 3) people on the list see her first.", 'the steps count with 1) 2) 3), so a bare "1." is never read as its own two word sentence');
  assert.ok(form.indexOf(next[0]) < form.indexOf('<p class="privacy">'), 'it sits just before the small print');
  assert.ok(rule('.next-steps').includes('font-size'), 'it is set in the same small type as the small print');
});

test('a good join answers with three steps and the first one already done', () => {
  assert.ok(js.includes("you're in. 1. joined, done. 2. we'll email when she learns something new. 3. tap the little phone to see your day."), 'the joined note counts off the steps');
  assert.ok(!js.includes("You're on the list! Tap the little phone to see the day you joined."), 'the old one line thanks is gone');
});

test('leaving the list sounds easy', () => {
  const privacy = form.match(/<p class="privacy">[\s\S]*?<\/p>/)[0];
  assert.ok(text(privacy).includes("Changed your mind? Email hello@heybelfy.com and you're off the list, no questions."), 'the small print offers an easy way out');
  assert.ok(!html.includes('Want off the list?'), 'the old wording is gone');
  assert.ok(privacy.includes('href="mailto:hello@heybelfy.com"'), 'the email is still a link');
});
