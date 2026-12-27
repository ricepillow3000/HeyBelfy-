import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css } from './source.mjs';
import { declaredAt, keyframes, rulesIn } from './css.mjs';
import { boot, node, flush } from './boot.mjs';

const plain = (s) => s.replace(/<[^>]+>/g, '').replace(/&#39;/g, "'").replace(/&amp;/g, '&');

test('John 2026-12-23: the headline says what Belfy is first, and 2026-12-27: the line under it says what she does, and still ends by saying she is not out yet and that joining means we email you when she is', () => {
  const lede = plain(html.match(/<p class="lede">([\s\S]*?)<\/p>/)[1]);
  assert.match(html, /<h1 id="hero-title">a floating robot seal /);
  assert.match(lede, /^She'll say hi when you get home\. When a friend is thinking of you, /);
  assert.match(lede, /We're still building her\. Join and we'll email you when she's out\.$/);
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

const THANKS = "you're in! tap the time machine to see the day you joined.";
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

test('the founder note ends on one ask in its own words, with only the song under it, and the page has one email box', () => {
  const letter = html.match(/<div class="letter">([\s\S]*?)<\/div>/)[1].trim();
  assert.match(letter, /<p>join the waitlist &amp; lmk what you think! :\)<\/p>$/);
  assert.equal([...html.matchAll(/class="drawn song"[^\n]*alt="my profile song"><\/button>\n\s*<div class="song-note"/g)].length, 2, 'in his note and in mj\'s');
  assert.equal((html.match(/id="email"/g) ?? []).length, 1, 'one email box');
});

test('on a phone the join note hugs its words, and the space under the form is still kept by the last grid row so nothing jumps', () => {
  assert.equal(declaredAt('.hero .form-note', 23.4)['min-height'], '5.75rem', 'empty, it holds the slot');
  const shown = declaredAt('.hero .form-note[data-state]', 23.4);
  assert.deepEqual([shown['min-height'], shown['align-self']], ['0', 'start'], 'with words in it, it shrinks to them');
  assert.equal(declaredAt('.hero .waitlist', 23.4)['grid-template-rows'], 'auto auto minmax(5.75rem,auto)');
});

test('Belfy is never an empty bubble on the first paint: her drawing is plain svg in the page with no entrance of its own, and no style or animation hides a part of her', () => {
  const logo = html.match(/<span class="logo-body">\s*(<svg[\s\S]*?<\/svg>)/)[1];
  assert.doesNotMatch(logo, /<style|<animate|<set\b|\sopacity=|display=|visibility=/);
  const parts = [...new Set([...logo.matchAll(/class="([^"]+)"/g)].flatMap((c) => c[1].split(/\s+/))), 'logo-body', 'win-logo'];
  const hers = rulesIn(css).filter(({ sels }) => sels.some((s) => parts.some((c) => new RegExp(`\\.${c}(?![\\w-])[^ >+~]*$|\\.logo-body`).test(s))));
  assert.ok(hers.length >= parts.length);
  const hides = (d) => ['opacity', 'visibility', 'clip-path'].some((k) => k in d) || d.display === 'none';
  for (const r of hers) {
    assert.equal(hides(r.decls), false, `${r.sels} hides her`);
    for (const [name] of (r.decls.animation ?? '').matchAll(/[a-z][\w-]*/g)) for (const frame of keyframes(name)) assert.equal(hides(frame.decls), false, `${name} on ${r.sels} hides her`);
  }
});
