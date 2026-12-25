import { test } from 'node:test';
import assert from 'node:assert/strict';
import { sayingYes } from './mail-lookup.mjs';
import site from '../worker.js';

const worker = sayingYes(site);

const post = (email, WAITLIST) =>
  worker.fetch(new Request('https://heybelfy.test/api/waitlist', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ email }) }), { WAITLIST });

test('an email must end at its last domain part: trailing junk after a real looking address is refused and nothing is saved', async () => {
  const saved = [];
  const WAITLIST = { get: async () => null, put: async (k) => { saved.push(k); } };
  for (const email of ['a@b.com1', 'a@b.co@x', 'a@b.co.', 'a@b.co-', 'a@b.co_x', 'a@b.co/x', `a@${'b'.repeat(64)}.co`]) {
    const res = await post(email, WAITLIST);
    assert.equal(res.status, 400, email);
  }
  assert.deepEqual(saved, []);
  assert.equal((await post('a@b.co', WAITLIST)).status, 200, 'a plain address still works');
});
