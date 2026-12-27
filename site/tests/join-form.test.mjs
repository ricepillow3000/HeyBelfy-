import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { sayingYes } from './mail-lookup.mjs';
import site from '../worker.js';
import { html, js } from './source.mjs';
import { boot, node, flush } from './boot.mjs';

const worker = sayingYes(site);

const KEY = 'heybelfy-joined';
const THANKS = "you're in! tap the time machine to see the day you joined.";
const SENT = 'almost there! we just emailed you a link. tap it to join. if it\'s not there, check spam or try tomorrow.';
const AGAIN = "you're on the list! the same email only counts once.";
const BAD = "Hmm, that email doesn't look quite right. Is the @ or the dot missing?";
const BUSY = "Whoa, that's a lot of tries in a row. Your email didn't save, so give it a minute and try again.";

const form = (name, trapped = false) => {
  const note = node({ textContent: '' });
  const button = node();
  const f = node({ name, email: node({ validity: { valid: true }, setAttribute() {}, removeAttribute() {}, focus() {} }), website: { value: trapped ? 'http://spam' : '' }, action: '/api/waitlist', reset() { this.resets = (this.resets ?? 0) + 1; }, querySelector: (sel) => (sel === '.form-note' ? note : button) });
  return Object.assign(f, { note, button });
};
const one = (options = {}) => {
  const a = form('hero', options.trapped);
  const env = boot({ ...options, lists: { '.waitlist': [a] } });
  return { a, env };
};
const reply = (body, ok = true) => async () => ({ ok, json: async () => body });

test('a form that works is cleared once and says to check the inbox, and coming back after the yes says thanks and keeps the day', async () => {
  const { a, env } = one({ fetch: reply({ message: THANKS }) });
  a.fire('submit');
  await flush();
  assert.equal(a.resets, 1, 'the form is emptied exactly once');
  assert.equal(a.note.textContent, SENT);
  assert.equal(a.note.dataset.state, 'ok');
  assert.deepEqual(env.storage, {});
  const back = one({ search: '?joined=1' });
  assert.equal(back.a.note.textContent, THANKS);
  assert.match(back.env.storage[KEY], /^\d{4}-\d\d-\d\dT/);
});

test('John 2026-12-26 "i signed up twice, fix that": a browser that joined before hears that the same email only counts once when it taps a link again, keeps its first day, and typing an email always says to check the inbox', async () => {
  const day = new Date(Date.now() - 86_400_000).toISOString();
  const storage = { [KEY]: day };
  const back = one({ storage: { ...storage }, search: '?joined=1' });
  assert.equal(back.a.note.textContent, AGAIN);
  assert.equal(back.a.note.dataset.state, 'ok');
  assert.equal(back.env.storage[KEY], day);

  const { a, env } = one({ storage: { ...storage }, fetch: reply({ message: THANKS }) });
  a.fire('submit');
  await flush();
  assert.equal(a.note.textContent, SENT);
  assert.equal(env.storage[KEY], day);

  assert.match(readFileSync(new URL('../privacy.html', import.meta.url), 'utf8'), /<code>heybelfy-joined<\/code>: the date and time you joined, so the page knows you're already in and the time machine can show the day\./);

  const { a: wrong } = one({ storage: { ...storage }, fetch: reply({ error: BAD }, false) });
  wrong.fire('submit');
  await flush();
  assert.equal(wrong.note.textContent, BAD);
});

test('a join the trap field caught still empties the form and says the same, and keeps no day', async () => {
  const { a, env } = one({ trapped: true, fetch: reply({ message: THANKS }) });
  a.fire('submit');
  await flush();
  assert.equal(a.resets, 1);
  assert.equal(a.note.textContent, SENT);
  assert.deepEqual(env.storage, {});
});

test('an error reply shows the error words, keeps what was typed, and does not empty it', async () => {
  const { a } = one({ fetch: reply({ error: BAD }, false) });
  a.fire('submit');
  await flush();
  assert.equal(a.note.textContent, BAD, 'the words the worker sent');
  assert.equal(a.note.dataset.state, 'error');
  assert.equal(a.resets, undefined, 'their email is still there to fix');
});

test('a network failure says so', async () => {
  const { a } = one({ fetch: async () => { throw new Error('offline'); } });
  a.fire('submit');
  await flush();
  assert.equal(a.note.textContent, "Hmm, that didn't go through. Try again in a minute? It's fine to send it twice.");
  assert.equal(a.note.dataset.state, 'error');
});

test('while it waits it says so, and the busy note is a state of its own', async () => {
  let answer;
  const wait = new Promise((r) => { answer = r; });
  const { a } = one({ fetch: () => wait.then(() => ({ ok: true, json: async () => ({ message: THANKS }) })) });
  a.fire('submit');
  await flush();
  assert.equal(a.note.textContent, 'Checking your email...');
  assert.equal(a.note.dataset.state, 'busy');
  answer();
  await flush();
  assert.equal(a.note.dataset.state, 'ok');
});

test('coming back from a plain form post: ?sent=1 says to check the inbox, ?joined=1 shows thanks, ?error=email the email message and ?error=busy says it was not saved, in the form', () => {
  for (const [search, text, state] of [['?sent=1', SENT, 'ok'], ['?joined=1', THANKS, 'ok'], ['?error=email', BAD, 'error'], ['?error=busy', BUSY, 'error']]) {
    const a = form('hero');
    boot({ lists: { '.waitlist': [a] }, search });
    assert.equal(a.note.textContent, text, search);
    assert.equal(a.note.dataset.state, state, `${search} state`);
    assert.deepEqual(a.note.scrolled, ['{"block":"nearest"}'], `${search} brings the note onto a small screen`);
  }
});

test('after a page opened with ?error=busy, a join that works replaces the stale message and drops the query so a reload stays quiet', async () => {
  const replaced = [];
  const a = form('hero');
  boot({ lists: { '.waitlist': [a] }, fetch: reply({ message: THANKS }), extra: { location: { search: '?error=busy', pathname: '/', hash: '' }, history: { pushState() {}, replaceState: (...args) => replaced.push(args) } } });
  assert.equal(a.note.textContent, BUSY);
  assert.deepEqual(replaced.map((args) => args[2]), ['/'], 'the busy query is dropped once the message is shown');
  a.fire('submit');
  await flush();
  assert.equal(a.note.textContent, SENT);
  assert.equal(a.note.dataset.state, 'ok');
});

test('the page has one join form, so the script keeps no list of notes to clear across forms', () => {
  assert.equal((html.match(/<form class="waitlist"/g) || []).length, 1);
  assert.doesNotMatch(js, /(?<!#)\bnotes\b|\bother\b(?!')/);
});

test('other query strings say nothing', () => {
  for (const search of ['', '?sent=0', '?joined=0', '?error=nonsense', '?error=constructor', '?joined=1x']) {
    const [a] = [form('hero')];
    boot({ lists: { '.waitlist': [a] }, search });
    assert.equal(a.note.textContent, '', search);
    assert.equal(a.note.dataset.state, undefined, search);
  }
});

test('the page script is deferred and the email field stops at 254 characters, as the worker does', () => {
  assert.match(html, /<script src="app\.js" defer><\/script>/);
  const inputs = [...html.matchAll(/<input\b[^>]*type="email"[^>]*>/g)].map((m) => m[0]);
  assert.equal(inputs.length, 1);
  for (const input of inputs) assert.match(input, /\bmaxlength="254"/);
});

test('every answer the worker sends as JSON says not to keep it, and the error note keeps ink on pink', async () => {
  const kv = { get: async () => null, put: async () => {} };
  const send = (body, headers = {}) => worker.fetch(new Request('https://heybelfy.test/api/waitlist', { method: 'POST', headers: { 'content-type': 'application/json', ...headers }, body: JSON.stringify(body) }), { WAITLIST: kv });
  const replies = [await send({ email: 'a@b.co' }), await send({ email: 'nope' }), await send({ email: 'a@b.co' }, { 'sec-fetch-site': 'cross-site' }), await send('x')];
  assert.deepEqual(replies.map((r) => r.status), [200, 400, 403, 400]);
  for (const r of replies) assert.equal(r.headers.get('cache-control'), 'no-store', `${r.status} is not cached`);
  const { declared } = await import('./css.mjs');
  const { resolve, ratio } = await import('./colour.mjs');
  const note = declared('.form-note[data-state=error]');
  assert.ok(ratio(resolve(note.color), resolve(note.background)) >= 4.5, `${note.color} on ${note.background}`);
});

test('a reply with no message in it (an empty body) still says something: the note is never a blank bar, good or bad', async () => {
  const good = one({ fetch: reply({}) });
  good.a.fire('submit');
  await flush();
  assert.match(good.a.note.textContent, /we just emailed you a link\. tap it to join/i, 'a good ask with no message says what to do');
  assert.equal(good.a.note.dataset.state, 'ok');
  const bad = one({ fetch: reply({}, false) });
  bad.a.fire('submit');
  await flush();
  assert.match(bad.a.note.textContent, /didn't go through/i, 'a failed join with no error says so');
  assert.equal(bad.a.note.dataset.state, 'error');
  const { css } = await import('./source.mjs');
  assert.match(css, /\.form-note\[data-state\]:empty\{[^}]*padding:0;background:none;box-shadow:none/, 'and an empty note never paints a bar');
});
