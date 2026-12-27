import { test } from 'node:test';
import assert from 'node:assert/strict';
import { sayingYes } from './mail-lookup.mjs';
import site from '../worker.js';
import { boot, node, flush } from './boot.mjs';

const worker = sayingYes(site);

const KEY = 'heybelfy-joined';
const BEFORE = "Join the list and I'll keep the day you joined.";
const DAY = 86_400_000;
const MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
const said = (d) => `You joined on ${d.getDate()} ${MONTHS[d.getMonth()]} ${d.getFullYear()} at 7:42 PM`;
const ago = (days) => new Date(new Date(Date.now() - days * DAY).setHours(19, 42, 0, 0));

const setup = ({ fetch, ...rest } = {}) => {
  const attrs = { 'aria-pressed': 'false' };
  const machine = node({ getAttribute: (k) => attrs[k] ?? null, setAttribute: (k, v) => { attrs[k] = v; } });
  const note = node({ textContent: '' });
  return { machine, note, ...boot({ fetch, pieces: { '.time-machine': machine, '.capsule-line': note }, ...rest }) };
};
const reply = (body) => async () => ({ ok: true, json: async () => body });
const press = (env) => { env.machine.fire('click'); return env.note.textContent; };

const kv = () => { const m = new Map(); return { m, get: async (k) => m.get(k) ?? null, put: async (k, v) => { m.set(k, v); } }; };
const post = (body, WAITLIST) => worker.fetch(new Request('https://heybelfy.test/api/waitlist', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }), { WAITLIST });

test('the worker answers a honeypot hit with the very same reply as a real join, and still saves nothing', async () => {
  const WAITLIST = kv();
  const res = await post({ email: 'bot@b.co', website: 'http://spam' }, WAITLIST);
  assert.equal(res.status, 200);
  assert.deepEqual(await res.json(), await (await post({ email: 'a@b.co' }, kv())).json());
  assert.equal(WAITLIST.m.size, 0);
});

test('a real join and a real duplicate still get the same reply, with no ignored flag', async () => {
  const WAITLIST = kv();
  const fresh = await (await post({ email: 'a@b.co' }, WAITLIST)).json();
  const again = await (await post({ email: 'a@b.co' }, WAITLIST)).json();
  assert.deepEqual(again, fresh);
  assert.ok(!('ignored' in fresh));
});

test('sending the form is never counted as a join on the client, trapped or not: only coming back after the yes is', async () => {
  const env = setup({ trapped: true, fetch: reply({ message: "You're on the list!" }) });
  env.form.fire('submit');
  await flush();
  assert.deepEqual(env.storage, {});
  assert.match(env.formNote.textContent, /we just emailed you a link\. tap it to join/);
  const real = setup({ fetch: reply({ message: "You're on the list!" }) });
  real.form.fire('submit');
  await flush();
  assert.deepEqual(real.storage, {});
  assert.ok(setup({ search: '?joined=1' }).storage[KEY]);
});

test('the saved join day is used only when it looks like an ISO date and is not in the future', () => {
  const when = ago(3);
  assert.equal(press(setup({ storage: { [KEY]: when.toISOString() } })), said(when));
  for (const bad of ['Mon Dec 07 2026', '2026', '12/07/2026', '2026-12-07', new Date(Date.now() + 2 * DAY).toISOString(), new Date(Date.now() + 400 * DAY).toISOString()]) {
    assert.equal(press(setup({ storage: { [KEY]: bad } })), BEFORE, bad);
  }
});

test('the saved join day expires after 30 days and is forgotten, not just hidden', () => {
  const fresh = ago(29);
  assert.equal(press(setup({ storage: { [KEY]: fresh.toISOString() } })), said(fresh));
  const storage = { [KEY]: ago(31).toISOString() };
  const env = setup({ storage });
  assert.equal(press(env), BEFORE);
  assert.ok(!(KEY in env.storage), 'the old day is removed');
});

test('a join after the old day expired saves a new day, and a fresh day is kept', () => {
  const stale = setup({ storage: { [KEY]: ago(40).toISOString() }, search: '?joined=1' });
  assert.ok(Math.abs(Date.parse(stale.storage[KEY]) - Date.now()) < 5000);
  const keep = ago(5).toISOString();
  const kept = setup({ storage: { [KEY]: keep }, search: '?joined=1' });
  assert.equal(kept.storage[KEY], keep);
});
