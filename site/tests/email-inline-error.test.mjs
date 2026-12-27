import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, sections } from './source.mjs';
import { declared, declaredAt } from './css.mjs';
import { resolve, ratio } from './colour.mjs';
import { boot, node, flush } from './boot.mjs';

const BAD = "Hmm, that email doesn't look quite right. Is the @ or the dot missing?";

const rig = ({ valid, reply = { ok: true, json: async () => ({ message: 'ok' }) } }) => {
  const note = node({ textContent: '' });
  const attrs = {};
  const email = node({ validity: { valid }, setAttribute(k, v) { attrs[k] = v; }, removeAttribute(k) { delete attrs[k]; }, focus() { this.focused = true; } });
  const button = node();
  const calls = [];
  const form = node({ email, website: { value: '' }, action: '/api/waitlist', reset() {}, querySelector: (sel) => (sel === '.form-note' ? note : button) });
  const env = boot({ lists: { '.waitlist': [form] }, fetch: async (...args) => { calls.push(args); return reply; } });
  return { form, email, attrs, note, calls, env };
};

test('a bad email is answered in the page, not by the browser bubble: the form skips the native check, and the script says it inline', () => {
  assert.equal((html.match(/<form class="waitlist"[^>]*\snovalidate>/g) ?? []).length, 1);
});

test('submitting a bad email shows the error in the note, marks the field, puts the cursor back in it and sends nothing', async () => {
  const r = rig({ valid: false });
  r.form.fire('submit');
  await flush();
  assert.equal(r.calls.length, 0, 'nothing is sent');
  assert.equal(r.note.textContent, BAD);
  assert.equal(r.note.dataset.state, 'error');
  assert.equal(r.attrs['aria-invalid'], 'true');
  assert.equal(r.email.focused, true);
});

test('a good email after a bad one clears the mark and sends', async () => {
  const r = rig({ valid: false });
  r.form.fire('submit');
  r.email.validity.valid = true;
  r.form.fire('submit');
  await flush();
  assert.equal(r.attrs['aria-invalid'], undefined);
  assert.equal(r.calls.length, 1);
});

test('the error is reachable: each field is described by its own note, and the note is a live region so a screen reader says it on submit', () => {
  for (const s of sections().filter((x) => x.cls === 'hero')) {
    const field = s.html.match(/<input id="(email[\w-]*)"[^>]*aria-describedby="([\w-]+)"/);
    assert.ok(field, `${s.cls}: the email field names its note`);
    assert.match(s.html, new RegExp(`<p class="form-note" id="${field[2]}" role="status" aria-live="polite"></p>`));
  }
  const ids = [...html.matchAll(/id="(note-[\w-]+)"/g)].map((m) => m[1]);
  assert.equal(new Set(ids).size, 1, 'one note');
});

test('the error looks like an error without colour alone: ink on pink, and the bad field gets a heavy ink line', () => {
  assert.ok(ratio(resolve(declared('.form-note[data-state=error]').color), resolve(declared('.form-note[data-state=error]').background)) >= 4.5);
  assert.match(declared('input[aria-invalid=true]')['box-shadow'], /0 0 0 2px var\(--words\)/);
});

test('an address the browser accepts but the server rejects (a@b) is marked and focused exactly like a client error: the field gets aria-invalid, the cursor goes back, the server words show in the note', async () => {
  const r = rig({ valid: true, reply: { ok: false, status: 400, json: async () => ({ error: "Hmm, that email doesn't look quite right. Is the @ or the dot missing?" }) } });
  r.form.fire('submit');
  await flush();
  assert.equal(r.calls.length, 1, 'it was sent, the browser said it was fine');
  assert.equal(r.note.textContent, "Hmm, that email doesn't look quite right. Is the @ or the dot missing?");
  assert.equal(r.note.dataset.state, 'error');
  assert.equal(r.attrs['aria-invalid'], 'true', 'the field is marked');
  assert.equal(r.email.focused, true, 'and the cursor is back in it');
});

test('a server refusal that is not about the email (a request that is too big) leaves the field alone', async () => {
  const r = rig({ valid: true, reply: { ok: false, status: 413, json: async () => ({ error: 'That request is too big.' }) } });
  r.form.fire('submit');
  await flush();
  assert.equal(r.note.dataset.state, 'error');
  assert.equal(r.attrs['aria-invalid'], undefined);
  assert.equal(r.email.focused, undefined);
});

test('the page coming back from a no-script post with ?error=email marks the field as well as saying it', () => {
  const attrs = {};
  const email = node({ validity: { valid: true }, setAttribute(k, v) { attrs[k] = v; }, removeAttribute() {}, focus() {} });
  const note = node({ textContent: '' });
  const form = node({ email, website: { value: '' }, action: '/api/waitlist', reset() {}, querySelector: (sel) => (sel === '.form-note' ? note : node()) });
  boot({ search: '?error=email', lists: { '.waitlist': [form] } });
  assert.equal(note.dataset.state, 'error');
  assert.equal(attrs['aria-invalid'], 'true');
});

test('John 2026-12-27, "assume every user is tired": an empty box gets the one next step, never blame, and an error never takes the Google button away on a phone', async () => {
  const r = rig({ valid: false });
  r.email.validity.valueMissing = true;
  r.form.fire('submit');
  await flush();
  assert.equal(r.note.textContent, 'pop your email in the box, then tap join.');
  assert.equal(r.calls.length, 0, 'nothing is sent');
  assert.equal(r.email.focused, true);
  assert.equal(declaredAt('.hero .form-note[data-state=error]+.extras', 23.4).display, 'flex');
});
