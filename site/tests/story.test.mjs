import { test } from 'node:test';
import assert from 'node:assert/strict';
import { sections } from './source.mjs';

const plain = (s) => s.replace(/<[^>]+>/g, ' ').replace(/&#39;/g, "'").replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
const part = (cls) => sections().find((s) => s.cls === cls)?.html ?? '';

test('right under "she lives in your room" one line says what she is and the problem she would fix', () => {
  const sub = part('meet').match(/<h2 id="meet-title">she lives in your room<\/h2>\s*<p class="meet-sub">([\s\S]*?)<\/p>/);
  assert.ok(sub, 'a line sits right under the title');
  assert.equal(plain(sub[1]), "a tiny floating seal who'd wake you up, so your phone isn't the first thing you see.");
});

test('the rooms end on a question that pulls you down into the notes', () => {
  const hook = part('meet').match(/<\/div>\s*<p class="cue">([\s\S]*?)<\/p>\s*<\/section>$/);
  assert.ok(hook, 'the question is the last thing in the rooms section, after the cards');
  assert.equal(plain(hook[1]), 'so why would two college kids build a floating seal? read our notes');
  assert.match(hook[1], /<a class="bevel" href="#founder">read our notes<\/a>/, 'a Win98 button that jumps to the notes');
});

test('after the notes, one line says honestly what happens next and asks once', () => {
  const next = part('note').match(/<\/div>\s*<p class="cue">([\s\S]*?)<\/p>\s*<\/section>$/);
  assert.ok(next, 'the last thing in the notes section is the honest line');
  assert.equal(plain(next[1]), "she's still a concept, learning to fly in a simulator. we'll email you when she has news. join the waitlist");
  assert.match(next[1], /<a class="bevel" href="#email">join the waitlist<\/a>/, 'one ask, a Win98 button that goes up to the email box');
  assert.doesNotMatch(plain(next[1]), /\d|soon|spots|limited|weekly|every week/i, 'no counts, no rush, no promise past news');
});
