import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css } from './source.mjs';
import { rulesIn } from './css.mjs';

const section = html.match(/<section class="note"[\s\S]*?<\/section>/)[0];
const letter = section.match(/<div class="letter">([\s\S]*?)<\/div>\s*<div class="byline">/)[1];
const plain = (s) => s.replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
const NOTE = [
  'hi,',
  'some days feel amazing, like you could chase every dream at once. other days feel heavy, and it&#39;s hard to shake off what&#39;s holding you back.',
  'on those days, the little things help most.',
  'and who doesn&#39;t love seals? they&#39;re cute, they&#39;re kind, and they always look happy to see you.',
  'that&#39;s belfy: she can&#39;t fold your laundry or walk your dog (we asked, she just blinked at us), but she&#39;ll cheer you on even when no one&#39;s watching.',
  'she&#39;d never say it out loud, but she&#39;s totally rooting for you.',
  'honestly, we&#39;re a lot like her.',
  'we&#39;re not the biggest team or the fastest, just three people set on making physical AI cute, for millions of people to use.',
  'she&#39;s being built right now, and as long as we keep going, we&#39;re still in the game. (not that i&#39;m getting sentimental or anything.)',
  'join the waitlist &amp; lmk what you think! :)',
];

test('John\'s note is on the page in his exact words and in order, plain, with nothing to open: no details, no summary, no read more, no bold, no highlight; none of his undecided draft lines ship', () => {
  const shown = [...letter.matchAll(/<p(?: class="hi")?>([\s\S]*?)<\/p>/g)].map((m) => plain(m[1]));
  assert.deepEqual(shown, NOTE);
  assert.equal((letter.match(/data-draft|<p hidden/g) || []).length, 0, 'no draft paragraph ships: their words wait in copy-for-john.md');
  assert.doesNotMatch(section, /<details|<summary|read more|read the whole note|<mark|<b>|<strong>(?!john, founder|(?:mj|ritojit), co-founder)/);
});

test('nothing in the css clips, folds or hides the note: no line clamp, no max height, no overflow hidden, no display none on the window (the laptop pop-up stops at the screen edge and scrolls its letter instead), the letter or its paragraphs', () => {
  for (const r of rulesIn()) {
    if (!r.sels.some((s) => /(^|\s)(\.win-founder|\.letter|\.letter p|\.note)(?![\w-])/.test(s) && !/::|\.note-/.test(s))) continue;
    for (const bad of ['-webkit-line-clamp', 'line-clamp', 'max-height', 'height']) assert.equal(r.decls[bad], bad === 'max-height' && r.sels.join() === '.win-founder.open' ? 'calc(100svh - 2rem)' : undefined, `${r.sels} sets ${bad}`);
    assert.ok(r.decls.display !== 'none' || ['[data-phone] .win-founder:not(.open)', '.win-founder .stick'].includes(r.sels.join()), `${r.sels} hides itself. Only a closed notes window on a laptop waits in the start menu, and its taped photos stay away`);
    assert.ok(!/hidden|clip/.test(r.decls.overflow ?? ''), `${r.sels} clips`);
  }
  assert.ok(css.includes('.win-founder.open .note-pages{overflow:auto}'), 'a letter taller than the screen scrolls');
  assert.doesNotMatch(css, /\.letter[^{]*\{[^}]*(visibility:hidden|opacity:0)/);
});
