import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html } from './source.mjs';

const text = (s) => s.replace(/<[^>]+>/g, '').replace(/&#39;/g, "'").replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
const letter = html.match(/<div class="letter">([\s\S]*?)<\/div>\s*<div class="byline">/)[1];
const shown = [...letter.matchAll(/<p>([\s\S]*?)<\/p>/g)].map((m) => text(m[1]));
const drafts = [...letter.matchAll(/<p data-draft hidden>([\s\S]*?)<\/p>/g)].map((m) => text(m[1]));

test('the letter keeps every one of John\'s words, plain, in short paragraphs', () => {
  assert.equal(shown.join(' '), [
    'hi friend,',
    "some days feel amazing, like you could chase every dream at once. other days feel heavy, and it's hard to shake off what's holding you back.",
    'on those days, the little things help most.',
    "and who doesn't love seals? they're cute, they're kind, and they always look happy to see you.",
    "that's belfy: she can't fold your laundry or walk your dog (we asked, she just blinked at us), but she'll cheer you on even when no one's watching.",
    "she'd never say it out loud, but she's totally rooting for you.",
    "honestly, we're a lot like her.",
    "we're not the biggest team or the fastest, just two people set on making physical AI cute, for millions of people to use.",
    "she's being built right now, and as long as we keep going, we're still in the game. (not that i'm getting sentimental or anything.)",
    'join the waitlist & lmk what you think! :)',
  ].join(' '));
  for (const p of shown) assert.ok(p.length <= 160, `too long: ${p}`);
  assert.doesNotMatch(letter, /<strong|<mark|<b>/);
});

test('the three draft paragraphs are not shipped: no hidden paragraph in the letter', () => {
  assert.deepEqual(drafts, []);
});
