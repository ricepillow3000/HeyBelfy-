import { test } from 'node:test';
import assert from 'node:assert/strict';
import worker from '../worker.js';
import { html } from './source.mjs';
import { boot, node, flush } from './boot.mjs';

const KEY = 'heybelfy-joined';
const THANKS = "You're on the list! We'll email you as we build her.";
const BAD = 'That email does not look right. Can you check it and try again?';
const BUSY = 'Whoa, that is a lot of sign-ups. Your email was not saved, so please try again in a minute.';

const form = (name, trapped = false) => {
  const note = node({ textContent: '' });
  const button = node();
  const f = node({ name, email: { validity: { valid: true }, setAttribute() {}, removeAttribute() {}, focus() {} }, website: { value: trapped ? 'http://spam' : '' }, action: '/api/waitlist', reset() { this.resets = (this.resets ?? 0) + 1; }, querySelector: (sel) => (sel === '.form-note' ? note : button) });
  return Object.assign(f, { note, button });
};
const two = (options = {}) => {
  const [a, b] = [form('hero'), form('end', options.trapped)];
  const env = boot({ ...options, lists: { '.waitlist': [a, b] } });
  return { a, b, env };
};
const reply = (body, ok = true) => async () => ({ ok, json: async () => body });

test('a join that works clears the form once, says thanks in that form only, and keeps the day for the time capsule', async () => {
  const { a, b, env } = two({ fetch: reply({ message: THANKS }) });
  b.fire('submit');
  await flush();
  assert.equal(b.resets, 1, 'the form is emptied exactly once');
  assert.equal(a.resets, undefined, 'the other form is left alone');
  assert.equal(b.note.textContent, THANKS);
  assert.equal(b.note.dataset.state, 'ok');
  assert.equal(a.note.dataset.state, undefined, 'the other note stays quiet');
  assert.match(env.storage[KEY], /^\d{4}-\d\d-\d\dT/);
});

test('a join the trap field caught still empties the form and says thanks, and keeps no day', async () => {
  const { b, env } = two({ trapped: true, fetch: reply({ message: THANKS }) });
  b.fire('submit');
  await flush();
  assert.equal(b.resets, 1);
  assert.equal(b.note.textContent, THANKS);
  assert.deepEqual(env.storage, {});
});

test('an error reply shows the error words in the form that was sent, keeps what was typed, and does not empty it', async () => {
  const { a, b } = two({ fetch: reply({ error: BAD }, false) });
  a.fire('submit');
  await flush();
  assert.equal(a.note.textContent, BAD, 'the words the worker sent');
  assert.equal(a.note.dataset.state, 'error');
  assert.equal(a.resets, undefined, 'their email is still there to fix');
  assert.equal(b.note.textContent, '', 'the other form says nothing');
  assert.equal(b.note.dataset.state, undefined);
});

test('a network failure says so in the form that was sent', async () => {
  const { a, b } = two({ fetch: async () => { throw new Error('offline'); } });
  b.fire('submit');
  await flush();
  assert.equal(b.note.textContent, 'Something went wrong. Please try again in a bit.');
  assert.equal(b.note.dataset.state, 'error');
  assert.equal(a.note.textContent, '');
});

test('while saving it says so, and the busy note is a state of its own', async () => {
  let answer;
  const wait = new Promise((r) => { answer = r; });
  const { a } = two({ fetch: () => wait.then(() => ({ ok: true, json: async () => ({ message: THANKS }) })) });
  a.fire('submit');
  await flush();
  assert.equal(a.note.textContent, 'Saving your spot on the list...');
  assert.equal(a.note.dataset.state, 'busy');
  answer();
  await flush();
  assert.equal(a.note.dataset.state, 'ok');
});

test('coming back from a plain form post: ?joined=1 shows thanks, ?error=email the email message and ?error=busy says it was not saved, in every form', () => {
  for (const [search, text, state] of [['?joined=1', THANKS, 'ok'], ['?error=email', BAD, 'error'], ['?error=busy', BUSY, 'error']]) {
    const [a, b] = [form('hero'), form('end')];
    boot({ lists: { '.waitlist': [a, b] }, search });
    for (const f of [a, b]) {
      assert.equal(f.note.textContent, text, `${search} in ${f.name}`);
      assert.equal(f.note.dataset.state, state, `${search} state`);
    }
  }
});

test('after a page opened with ?error=busy, a join that works clears the stale message in both forms and drops the query so a reload stays quiet', async () => {
  const replaced = [];
  const [a, b] = [form('hero'), form('end')];
  boot({ lists: { '.waitlist': [a, b] }, fetch: reply({ message: THANKS }), extra: { location: { search: '?error=busy', pathname: '/', hash: '' }, history: { pushState() {}, replaceState: (...args) => replaced.push(args) } } });
  assert.equal(a.note.textContent, BUSY);
  assert.deepEqual(replaced.map((args) => args[2]), ['/'], 'the busy query is dropped once the message is shown');
  b.fire('submit');
  await flush();
  assert.equal(b.note.textContent, THANKS);
  assert.equal(a.note.textContent, '', 'the other form no longer says the email was not saved');
  assert.equal(a.note.dataset.state, undefined);
});

test('a join that works clears only the message left by the page address: the field mark goes too, and a form with its own newer failure keeps it', async () => {
  const marked = (f) => Object.assign(f.email, { setAttribute(k) { this[k] = 'true'; }, removeAttribute(k) { delete this[k]; } });
  let answer = reply({ error: 'Something went wrong. Please try again in a bit.' }, false);
  const [a, b] = [form('hero'), form('end')];
  [a, b].forEach(marked);
  boot({ lists: { '.waitlist': [a, b] }, search: '?error=email', fetch: (...args) => answer(...args) });
  assert.equal(a.email['aria-invalid'], 'true');
  b.fire('submit');
  await flush();
  assert.equal(b.note.dataset.state, 'error', 'the end form now shows its own failed save');
  answer = reply({ message: THANKS });
  a.fire('submit');
  await flush();
  assert.equal(a.note.textContent, THANKS);
  assert.equal(b.note.dataset.state, 'error', 'the end form keeps its own newer failure');
  const [c, d] = [form('hero'), form('end')];
  [c, d].forEach(marked);
  boot({ lists: { '.waitlist': [c, d] }, search: '?error=email', fetch: reply({ message: THANKS }) });
  c.fire('submit');
  await flush();
  assert.equal(d.note.textContent, '', 'the stale email message is cleared');
  assert.equal(d.email['aria-invalid'], undefined, 'and so is its red field mark');
});

test('other query strings say nothing', () => {
  for (const search of ['', '?joined=0', '?error=other', '?joined=1x']) {
    const [a] = [form('hero')];
    boot({ lists: { '.waitlist': [a] }, search });
    assert.equal(a.note.textContent, '', search);
    assert.equal(a.note.dataset.state, undefined, search);
  }
});

test('the page script is deferred and both email fields stop at 254 characters, as the worker does', () => {
  assert.match(html, /<script src="app\.js" defer><\/script>/);
  const inputs = [...html.matchAll(/<input\b[^>]*type="email"[^>]*>/g)].map((m) => m[0]);
  assert.equal(inputs.length, 2);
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
  const good = two({ fetch: reply({}) });
  good.b.fire('submit');
  await flush();
  assert.match(good.b.note.textContent, /on the list/i, 'a good join with no message says thanks');
  assert.equal(good.b.note.dataset.state, 'ok');
  const bad = two({ fetch: reply({}, false) });
  bad.b.fire('submit');
  await flush();
  assert.match(bad.b.note.textContent, /something went wrong/i, 'a failed join with no error says so');
  assert.equal(bad.b.note.dataset.state, 'error');
  const { css } = await import('./source.mjs');
  assert.match(css, /\.form-note\[data-state\]:empty\{[^}]*padding:0;background:none;box-shadow:none/, 'and an empty note never paints a bar');
});
