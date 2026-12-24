import { test } from 'node:test';
import assert from 'node:assert/strict';
import { sections } from './source.mjs';

const plain = (s) => s.replace(/<[^>]+>/g, ' ').replace(/&#39;/g, "'").replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
const part = (cls) => sections().find((s) => s.cls === cls)?.html ?? '';

test('the pitch ends on a question that pulls you down into the notes (John 2026-12-23: it has its own window, "why a seal")', () => {
  const hook = part('meet').match(/<p class="cue">([\s\S]*?)<\/p>\s*<\/div>\s*<\/div>\s*<\/section>$/);
  assert.ok(hook, 'the question is the last thing in the section, after the other windows');
  assert.equal(plain(hook[1]), 'so why would two college kids build a floating seal? read our notes');
  assert.match(hook[1], /<a class="bevel" href="#founder">read our notes<\/a>/, 'a Win98 button that jumps to the notes');
});

test('John 2026-12-23: after the notes, the last window is the ask: one honest pitch, one button up to the email box, no rush', () => {
  const ask = part('note').match(/<div class="tile tile-ask reveal">[\s\S]*?<div class="tile-body">([\s\S]*?)<\/div>\s*<\/div>\s*<\/section>$/);
  assert.ok(ask, 'the last thing in the notes section is the ask');
  assert.equal(plain(ask[1]), "all we need is your email joining is free. belfy is still a concept, so she has no price yet, and you'll see it before anyone pays. every email tells us somebody wants her. join the waitlist");
  assert.deepEqual(ask[1].match(/<a [^>]*>[^<]*<\/a>/g), ['<a class="bevel" href="#email">join the waitlist</a>'], 'one ask, a Win98 button that goes up to the email box');
  assert.doesNotMatch(plain(ask[1]), /\d|soon|spots|limited|weekly|every week/i, 'no counts, no rush, no promise past news');
});
