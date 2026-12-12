import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js } from './source.mjs';
import { boot, node } from './boot.mjs';

const plain = (s) => s.replace(/<[^>]+>/g, ' ').replace(/&#39;/g, "'").replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
const founder = html.match(/<section class="note"[\s\S]*?<\/section>/)[0];
const grab = (re, from = html) => from.match(re)?.[1];

test('the letter ships only the words John has settled: no hidden draft paragraphs are in the page (they live in copy-for-john.md)', () => {
  assert.doesNotMatch(html, /data-draft|<p[^>]* hidden>/);
  assert.doesNotMatch(plain(html), /helium|floating|floats?\b/i, 'no helium and no floating anywhere in the words');
});

test('the signature line sits at the end of the letter, after the last line of the whole note', () => {
  assert.equal(plain(grab(/<p class="signature">([\s\S]*?)<\/p>/, founder)), 'john (current favorite word: matterhorn)');
  assert.ok(founder.indexOf('class="signature"') > founder.indexOf('lmk what you think'), 'after the last line');
});

test('no startup filler anywhere in the words on the page', () => {
  const words = plain(html.replace(/<(script|style)[\s\S]*?<\/\1>/g, ''));
  for (const stock of ['accountability', 'amplifier', 'seamless', 'elevate', 'journey', 'empower', 'leverage', 'unlock', 'revolution', 'cutting-edge', 'next-generation', 'game-chang', 'world-class', 'synergy', 'solution']) {
    assert.ok(!words.toLowerCase().includes(stock), stock);
  }
  assert.match(words, /made by two college students/);
});

const word = (env, text, target = {}) => { for (const key of text) env.windowEvents.keydown[0]({ key, target, ctrlKey: false, metaKey: false, altKey: false }); };
const wordBoot = () => {
  const sticker = node({ hidden: true });
  const mountain = node({ attrs: {}, setAttribute(k, v) { this.attrs[k] = v; } });
  return { sticker, mountain, env: boot({ pieces: { '.word-note': sticker, '.mountain': mountain } }) };
};

test('typing matterhorn anywhere plants the flag and shows the sticker, and nothing else', () => {
  const { env, sticker, mountain } = wordBoot();
  word(env, 'matterho');
  assert.equal(sticker.hidden, true, 'not yet');
  word(env, 'rn');
  assert.equal(sticker.hidden, false);
  assert.equal(mountain.classList.contains('planted'), true);
  assert.equal(mountain.attrs['aria-pressed'], true);
  assert.deepEqual(env.storage, {}, 'nothing is saved: the flag is a bonus for this visit');
});

test('the word works after other typing, ignores capitals, shortcuts and form fields, and a near miss does nothing', () => {
  const near = wordBoot();
  word(near.env, 'matterhorm');
  word(near.env, 'x');
  assert.equal(near.sticker.hidden, true);
  for (const other of ['horn', 'thorn', 'hawthorn', 'xmatterhor']) {
    const wrong = wordBoot();
    word(wrong.env, other);
    assert.equal(wrong.sticker.hidden, true, `${other} is not the word`);
  }
  const late = wordBoot();
  word(late.env, 'hello MATTERHORN');
  assert.equal(late.sticker.hidden, false);
  const field = wordBoot();
  word(field.env, 'matterhorn', { closest: (s) => (/input/.test(s) ? {} : null) });
  assert.equal(field.sticker.hidden, true, 'typing in the email box is private');
  const keys = wordBoot();
  for (const key of 'matterhorn') keys.env.windowEvents.keydown[0]({ key, ctrlKey: true, target: {} });
  assert.equal(keys.sticker.hidden, true, 'ctrl shortcuts are not the word');
  const named = wordBoot();
  for (const key of ['Shift', ...'matterhorn']) named.env.windowEvents.keydown[0]({ key, target: {} });
  assert.equal(named.sticker.hidden, false);
});

test('the sticker is a dismissible note, and Belfy no longer flips: the tumble is gone', () => {
  assert.match(html, /<div class="word-note" hidden>[\s\S]*?john's favorite word right now: matterhorn[\s\S]*?<button[^>]*aria-label="close sticker"/);
  assert.doesNotMatch(css, /tumble/);
  assert.doesNotMatch(js, /tumble/);
});

test('the page is honest: no made up numbers of people and no made up quotes', () => {
  assert.doesNotMatch(plain(html), /\b\d+\s+(friends|comments|visitors|views|fans|members|signatures)\b/i, 'no made up numbers of people');
  assert.doesNotMatch(plain(html), /testimonial|"[^"]*" ?- ?[A-Z][a-z]+ [A-Z]\./, 'no made up quotes');
  assert.match(plain(html), /Belfy is a concept and doesn't exist yet/, 'and it says plainly that she is a concept');
});
