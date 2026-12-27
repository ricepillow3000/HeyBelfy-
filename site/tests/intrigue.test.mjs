import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css } from './source.mjs';
import { declaredAt } from './css.mjs';
import { boot, node, flush } from './boot.mjs';

const plain = (s) => s.replace(/<[^>]+>/g, '').replace(/&#39;/g, "'").replace(/&amp;/g, '&');

test('John 2026-12-23: the hero line now says what Belfy is first, and 2026-12-27: in three short sentences it still ends by saying she is not out yet and that joining means you hear first', () => {
  const lede = plain(html.match(/<p class="lede">([\s\S]*?)<\/p>/)[1]);
  assert.match(lede, /^We're building a little robot seal /);
  assert.match(lede, /She's not out yet\. Join and hear first\.$/);
  assert.doesNotMatch(lede, /\u2014/);
});

const BAD = "Hmm, that email doesn't look quite right. Is the @ or the dot missing?";
const rig = (valid) => {
  const note = node({ textContent: '' });
  const attrs = {};
  const email = node({ validity: { valid }, setAttribute(k, v) { attrs[k] = v; }, removeAttribute(k) { delete attrs[k]; }, focus() {} });
  const form = node({ email, website: { value: '' }, action: '/api/waitlist', reset() {}, querySelector: (sel) => (sel === '.form-note' ? note : node()) });
  boot({ lists: { '.waitlist': [form] }, fetch: async () => ({ ok: true, json: async () => ({}) }) });
  return { form, email, note, attrs };
};

test('after a bad email, fixing it clears the red note and the mark right away, before any resubmit', () => {
  const r = rig(false);
  r.form.fire('submit');
  assert.equal(r.note.textContent, BAD);
  assert.equal(r.attrs['aria-invalid'], 'true');
  r.email.fire('input');
  assert.equal(r.note.textContent, BAD, 'still wrong, still told');
  r.email.validity.valid = true;
  r.email.fire('input');
  assert.equal(r.note.textContent, '');
  assert.equal(r.note.dataset.state, undefined);
  assert.equal(r.attrs['aria-invalid'], undefined);
});

test('typing before any submit never nags: no note and no mark while the email is half typed', () => {
  const r = rig(false);
  r.email.fire('input');
  assert.equal(r.note.textContent, '');
  assert.equal(r.note.dataset.state, undefined);
  assert.equal(r.attrs['aria-invalid'], undefined);
});

test('a good email typed after the thank you leaves the thank you alone', async () => {
  const r = rig(true);
  r.form.fire('submit');
  await flush();
  assert.equal(r.note.dataset.state, 'ok');
  r.email.fire('input');
  assert.equal(r.note.dataset.state, 'ok');
});

const THANKS = "you're in. 1. joined. 2. news only. 3. tap the time machine.";
const joined = ({ reply, search } = {}) => {
  const added = { machine: [], bubble: [] };
  const toy = (log, extra) => node({ getAnimations: () => [], classList: { add: (c) => log.push(c), remove() {}, contains: () => false }, ...extra });
  const machine = toy(added.machine);
  const bubble = toy(added.bubble);
  const mood = node({ textContent: 'happy' });
  const note = node({ textContent: '' });
  const email = node({ validity: { valid: true }, setAttribute() {}, removeAttribute() {}, focus() {} });
  const form = node({ email, website: { value: '' }, action: '/api/waitlist', reset() {}, querySelector: (sel) => (sel === '.form-note' ? note : node()) });
  boot({ pieces: { '.time-machine': machine, '.win-logo': bubble, '.mood': mood }, lists: { '.waitlist': [form] }, fetch: async () => reply, search });
  return { form, note, added, bubble, mood };
};

test('John 2026-12-23: after a real success (the yes) the thank you shows, the time machine hops once like the phone did, and Belfy pokes and is glad, with no words over her', () => {
  const r = joined({ search: '?joined=1' });
  assert.equal(r.note.textContent, THANKS);
  assert.equal(r.note.dataset.state, 'ok');
  assert.deepEqual(r.added.machine, ['hop']);
  assert.deepEqual(r.added.bubble, ['poked']);
  assert.equal(r.bubble.dataset.mood, 'glad');
  assert.equal(r.mood.textContent, 'glad', 'a screen reader hears it too');
});

test('errors stay as they are: no hop, no cheer', async () => {
  for (const reply of [{ ok: false, status: 500, json: async () => ({ error: 'nope' }) }, { ok: false, status: 400, json: async () => ({}) }]) {
    const r = joined({ reply });
    r.form.fire('submit');
    await flush();
    assert.equal(r.note.dataset.state, 'error');
    assert.deepEqual(r.added.machine, []);
    assert.deepEqual(r.added.bubble, []);
    assert.notEqual(r.bubble.dataset.mood, 'glad');
  }
});

test('her glad mood ends the next time she is touched', () => {
  const r = joined({ search: '?joined=1' });
  assert.equal(r.bubble.dataset.mood, 'glad');
  r.bubble.fire('pointerenter');
  assert.equal(r.bubble.dataset.mood, 'curious');
});

test('the founder note ends on one ask: a join pill like the hero one that goes up to the email box', () => {
  const letter = html.match(/<div class="letter">([\s\S]*?)<\/div>/)[1].trim();
  assert.match(letter, /<p>join the waitlist &amp; lmk what you think! :\)<\/p>$/);
  assert.match(html, /class="glossy song"[^\n]*\n\s*<a class="glossy button button-main" href="#email"><i class="pill-shine" aria-hidden="true"><\/i>join the waitlist<\/a>/);
  assert.equal((html.match(/id="email"/g) ?? []).length, 1, 'the pill points at one email box');
});

test('the privacy line holds the age and agreement sentence, the link we email and the way off, and leaves what we save and the news only promise to the privacy page', () => {
  const line = plain(html.match(/<p class="privacy">([\s\S]*?)<\/p>/)[1]);
  assert.equal(line, "By joining you agree to our terms and privacy page and confirm you're 13 or older. We email a link to check it's you. To leave, email hello@heybelfy.com.");
  assert.doesNotMatch(line, /we only save/i);
  assert.match(readFileSync(new URL('../privacy.html', import.meta.url), 'utf8'), /We'll only email you about Belfy/);
  assert.match(html, /<p class="privacy">[^]*<a href="mailto:hello@heybelfy\.com">hello@heybelfy\.com<\/a>\.<\/p>/);
});

test('on a phone the join note hugs its words, and the space under the form is still kept by the last grid row so nothing jumps', () => {
  assert.equal(declaredAt('.hero .form-note', 23.4)['min-height'], '4.25rem', 'empty, it holds the slot');
  const shown = declaredAt('.hero .form-note[data-state]', 23.4);
  assert.deepEqual([shown['min-height'], shown['align-self']], ['0', 'start'], 'with words in it, it shrinks to them');
  assert.equal(declaredAt('.hero .waitlist', 23.4)['grid-template-rows'], 'auto auto minmax(4.25rem,auto)');
});

test('Belfy is never an empty bubble on the first paint: her swim in starts partway through, with her already in place', () => {
  const delay = css.match(/\.logo-body svg \*\{animation-delay:(-[\d.]+)s\}/);
  assert.ok(delay, 'the delay rule is there, and the brand svg itself is untouched');
  const into = -parseFloat(delay[1]);
  assert.ok(into >= 1.92 && into < 4, `starts ${into}s into a 4s swim, after she has settled at 48 percent`);
});
