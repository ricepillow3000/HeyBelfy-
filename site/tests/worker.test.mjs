import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { sayingYes } from './mail-lookup.mjs';
import site from '../worker.js';

const worker = sayingYes(site);

function fakeKV() {
  const m = new Map();
  return {
    m,
    get: async (k) => m.get(k) ?? null,
    put: async (k, v) => {
      if (new TextEncoder().encode(k).length > 512) throw new Error('KV PUT failed: 414 key too long');
      m.set(k, v);
    },
  };
}

const post = (body, env, { form = false, headers = {} } = {}) =>
  worker.fetch(
    new Request('https://heybelfy.test/api/waitlist', {
      method: 'POST',
      headers: { 'content-type': form ? 'application/x-www-form-urlencoded' : 'application/json', ...headers },
      body: form ? new URLSearchParams(body).toString() : JSON.stringify(body),
    }),
    env,
  );

test('only the email, when they asked and when they said yes are saved, and any extra field a visitor sends is ignored, never stored', async () => {
  const WAITLIST = fakeKV();
  const res = await post({ email: 'a@b.co', use: 'alarm', name: 'Pat', phone: '555', extra: { deep: 1 } }, { WAITLIST });
  assert.equal(res.status, 200);
  const saved = JSON.parse(WAITLIST.m.get('a@b.co'));
  assert.deepEqual(Object.keys(saved).sort(), ['confirmedAt', 'createdAt', 'email']);
  assert.equal(saved.email, 'a@b.co');
  assert.ok(!Number.isNaN(Date.parse(saved.createdAt)));
  assert.doesNotMatch(JSON.stringify({ ...JSON.parse(WAITLIST.m.get('a@b.co')), createdAt: undefined, confirmedAt: undefined }), /alarm|Pat|555|deep/, 'the saved email and nothing else, ignoring the random digits of the time');
});

test('bad emails get 400 JSON and nothing is saved', async () => {
  const WAITLIST = fakeKV();
  for (const email of ['', 'nope', 'a@b', 'a b@c.co', undefined, 'a@b.co'.padStart(260, 'x')]) {
    const res = await post({ email }, { WAITLIST });
    assert.equal(res.status, 400);
    assert.match(res.headers.get('content-type'), /application\/json/);
    assert.ok((await res.json()).error);
  }
  assert.equal(WAITLIST.m.size, 0);
});

test('duplicate is not saved twice and the reply is identical to a new signup', async () => {
  const WAITLIST = fakeKV();
  const fresh = await post({ email: 'a@b.co', use: 'alarm' }, { WAITLIST });
  const freshBody = await fresh.text();
  const first = WAITLIST.m.get('a@b.co');
  const res = await post({ email: 'A@B.co', use: 'study buddy' }, { WAITLIST });
  assert.equal(res.status, fresh.status);
  assert.equal(await res.text(), freshBody);
  assert.equal(WAITLIST.m.size, 1);
  assert.equal(WAITLIST.m.get('a@b.co'), first);
});

test('honeypot hit is ignored: looks fine, saves nothing', async () => {
  const WAITLIST = fakeKV();
  const res = await post({ email: 'bot@b.co', website: 'http://spam' }, { WAITLIST });
  assert.equal(res.status, 200);
  assert.equal(WAITLIST.m.size, 0);
});

test('wrong method gets 405 and no listing endpoint', async () => {
  const WAITLIST = fakeKV();
  await post({ email: 'a@b.co' }, { WAITLIST });
  const get = await worker.fetch(new Request('https://heybelfy.test/api/waitlist'), { WAITLIST });
  assert.equal(get.status, 405);
  assert.ok(!(await get.text()).includes('a@b.co'));
  const put = await worker.fetch(new Request('https://heybelfy.test/api/waitlist', { method: 'PUT' }), { WAITLIST });
  assert.equal(put.status, 405);
});

test('email is trimmed and lowercased', async () => {
  const WAITLIST = fakeKV();
  await post({ email: '  Mixed.Case@Example.COM ' }, { WAITLIST });
  assert.ok(WAITLIST.m.has('mixed.case@example.com'));
});

test('form post goes back to /?sent=1, and the yes saves', async () => {
  const WAITLIST = fakeKV();
  const res = await post({ email: 'f@b.co', use: 'routines' }, { WAITLIST }, { form: true });
  assert.equal(res.status, 303);
  assert.equal(res.headers.get('location'), '/?sent=1#sent');
  assert.ok(WAITLIST.m.has('f@b.co'));
});

test('non-JSON, non-form bodies get 415 JSON, not a crash', async () => {
  const WAITLIST = fakeKV();
  const url = 'https://heybelfy.test/api/waitlist';
  const plain = await worker.fetch(new Request(url, { method: 'POST', headers: { 'content-type': 'text/plain' }, body: 'hi' }), { WAITLIST });
  assert.equal(plain.status, 415);
  assert.ok((await plain.json()).error);
  const none = await worker.fetch(new Request(url, { method: 'POST' }), { WAITLIST });
  assert.equal(none.status, 415);
});

test('non-ASCII emails are rejected before KV can choke on the key', async () => {
  const WAITLIST = fakeKV();
  const res = await post({ email: '中'.repeat(240) + '@b.co' }, { WAITLIST });
  assert.equal(res.status, 400);
  assert.equal(WAITLIST.m.size, 0);
});

test('a bad email from a form redirects to /?error=email', async () => {
  const WAITLIST = fakeKV();
  const res = await post({ email: 'nope' }, { WAITLIST }, { form: true });
  assert.equal(res.status, 303);
  assert.equal(res.headers.get('location'), '/?error=email#error');
  assert.equal(WAITLIST.m.size, 0);
});

test('cross-site posts get 403, same-origin ones work', async () => {
  const WAITLIST = fakeKV();
  const bad = await post({ email: 'x@b.co' }, { WAITLIST }, { headers: { 'sec-fetch-site': 'cross-site' } });
  assert.equal(bad.status, 403);
  assert.equal(WAITLIST.m.size, 0);
  const ok = await post({ email: 'x@b.co' }, { WAITLIST }, { headers: { 'sec-fetch-site': 'same-origin' } });
  assert.equal(ok.status, 200);
});

test('bodies over 4 KB get 413 before parsing', async () => {
  const WAITLIST = fakeKV();
  const res = await post({ email: 'big@b.co' }, { WAITLIST }, { headers: { 'content-length': '5000' } });
  assert.equal(res.status, 413);
  assert.equal(WAITLIST.m.size, 0);
});

test('a streamed body over 4 KB with no content-length still gets 413, and nothing is saved', async () => {
  const WAITLIST = fakeKV();
  const big = new TextEncoder().encode(JSON.stringify({ email: 'big@b.co', pad: 'x'.repeat(200_000) }));
  const body = new ReadableStream({ start(c) { for (let i = 0; i < big.length; i += 8192) c.enqueue(big.slice(i, i + 8192)); c.close(); } });
  const res = await worker.fetch(new Request('https://heybelfy.test/api/waitlist', { method: 'POST', headers: { 'content-type': 'application/json' }, body, duplex: 'half' }), { WAITLIST });
  assert.equal(res.status, 413);
  assert.equal(WAITLIST.m.size, 0);
});

test('a body stream that breaks mid-read gets a 400 JSON answer, and nothing is saved', async () => {
  const WAITLIST = fakeKV();
  let sent = false;
  const body = new ReadableStream({ pull(c) { if (sent) return c.error(new Error('connection dropped')); sent = true; c.enqueue(new TextEncoder().encode('{"email":"a@b.co"}')); } });
  const res = await worker.fetch(new Request('https://heybelfy.test/api/waitlist', { method: 'POST', headers: { 'content-type': 'application/json' }, body, duplex: 'half' }), { WAITLIST });
  assert.equal(sent, true);
  assert.equal(res.status, 400);
  assert.deepEqual(await res.json(), { error: 'Please send an email.' });
  assert.equal(WAITLIST.m.size, 0);
});

test('every reply from the sign-up route says nosniff and never lets another site frame it', async () => {
  const WAITLIST = fakeKV();
  const replies = [
    await post({ email: 'a@b.co' }, { WAITLIST }),
    await post({ email: 'nope' }, { WAITLIST }),
    await post({ email: 'a@b.co' }, { WAITLIST }, { form: true }),
    await worker.fetch(new Request('https://heybelfy.test/api/waitlist'), { WAITLIST }),
    await worker.fetch(new Request('https://heybelfy.test/nope'), { WAITLIST }),
  ];
  assert.deepEqual(replies.map((r) => r.status), [200, 400, 303, 405, 404]);
  for (const r of replies) {
    assert.equal(r.headers.get('x-content-type-options'), 'nosniff', String(r.status));
    assert.equal(r.headers.get('content-security-policy'), "frame-ancestors 'none'", String(r.status));
  }
});

test('the worker reads the content-type header once and hands it on', () => {
  assert.equal((readFileSync(new URL('../worker.js', import.meta.url), 'utf8').match(/headers\.get\('content-type'\)/g) || []).length, 1);
});

test('emails with < > " or doubled dots are rejected', async () => {
  const WAITLIST = fakeKV();
  for (const email of ['a<b@c.co', 'a>b@c.co', 'a"b@c.co', 'a@b..co', 'a..b@c.co']) {
    const res = await post({ email }, { WAITLIST });
    assert.equal(res.status, 400, email);
  }
  assert.equal(WAITLIST.m.size, 0);
});

const limiter = (success) => {
  const keys = [];
  return { keys, limit: async ({ key }) => (keys.push(key), { success }) };
};

test('over the sign-up limit gets 429 JSON and nothing is saved', async () => {
  const WAITLIST = fakeKV();
  const res = await post({ email: 'a@b.co' }, { WAITLIST, SIGNUP_LIMITER: limiter(false) });
  assert.equal(res.status, 429);
  assert.match(res.headers.get('content-type'), /application\/json/);
  assert.ok((await res.json()).error);
  assert.equal(WAITLIST.m.size, 0);
});

test('under the limit saves as before, counted per cf-connecting-ip', async () => {
  const WAITLIST = fakeKV();
  const SIGNUP_LIMITER = limiter(true);
  const res = await post({ email: 'a@b.co' }, { WAITLIST, SIGNUP_LIMITER }, { headers: { 'cf-connecting-ip': '1.2.3.4', 'x-forwarded-for': '9.9.9.9', 'x-real-ip': '8.8.8.8' } });
  assert.equal(res.status, 200);
  assert.equal(WAITLIST.m.size, 1);
  assert.deepEqual(SIGNUP_LIMITER.keys, ['1.2.3.4']);
});

test('a plain form over the sign-up limit goes back to the page, not to raw JSON, and nothing is saved', async () => {
  const WAITLIST = fakeKV();
  const res = await post({ email: 'f@b.co' }, { WAITLIST, SIGNUP_LIMITER: limiter(false) }, { form: true });
  assert.equal(res.status, 303);
  assert.equal(res.headers.get('location'), '/?error=busy#error');
  assert.equal(WAITLIST.m.size, 0);
});

test('no limiter binding still works', async () => {
  const WAITLIST = fakeKV();
  const res = await post({ email: 'a@b.co' }, { WAITLIST });
  assert.equal(res.status, 200);
  assert.equal(WAITLIST.m.size, 1);
});

test('one phone switching IPv6 addresses in its own /64 block shares one sign-up count, other blocks and IPv4 keep their own', async () => {
  const SIGNUP_LIMITER = limiter(true);
  for (const ip of ['2001:db8:aa:bb::1', '2001:0DB8:00aa:bb:1:2:3:4', '2001:db8:aa:cc::1', '1.2.3.4', '::ffff:1.2.3.4']) {
    await post({ email: 'a@b.co' }, { WAITLIST: fakeKV(), SIGNUP_LIMITER }, { headers: { 'cf-connecting-ip': ip } });
  }
  const [a, b, c, d, e] = SIGNUP_LIMITER.keys;
  assert.equal(a, b, 'two addresses in the same /64 are one person');
  assert.notEqual(a, c, 'a different /64 is someone else');
  assert.equal(d, '1.2.3.4');
  assert.notEqual(e, a, 'an IPv4 address written as IPv6 is not lumped with others');
});
