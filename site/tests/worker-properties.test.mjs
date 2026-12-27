import { test } from 'node:test';
import assert from 'node:assert/strict';
import { sayingYes } from './mail-lookup.mjs';
import site from '../worker.js';
import { rng, picker } from './random.mjs';

const worker = sayingYes(site);

const GOOD = ['a@b.co', 'Pat.Lee+tag@Mail.Example.org', 'x_1%y-z@sub.a-b.io', '  spaced@b.co  ', `${'l'.repeat(64)}@b.co`];
const BAD = ['', ' ', 'nope', 'a@b', 'a..b@c.co', 'a@b..co', 'a@@b.co', 'a b@c.co', 'é@b.co', 'a@b.co\n<b>', '"a"@b.co', `${'l'.repeat(65)}@b.co`, `a@${'long-part.'.repeat(26)}co`, 'a@b.c0m'];
const ODD = [null, 0, 7, true, [], ['a@b.co', 'c@d.co'], {}, { toString: 1, valueOf: 1 }, { toString: null }];
const TYPES = ['application/json', 'Application/JSON', 'application/json; charset=utf-8', 'application/x-www-form-urlencoded', 'Application/X-WWW-Form-Urlencoded', 'text/plain', 'multipart/form-data', ''];
const EXTRA = [{}, {}, {}, { website: 'spam' }, { name: 'Pat', email2: 'z@z.co' }, { note: 'n'.repeat(5000) }];

test('property: whatever is sent to the sign-up, it answers politely, and it saves exactly one good email or nothing', async () => {
  for (let seed = 1; seed <= 1500; seed++) {
    const random = rng(seed);
    const pick = picker(random);
    const kept = new Map();
    const env = { WAITLIST: { get: async (k) => kept.get(k) ?? null, put: async (k, v) => { kept.set(k, v); } } };
    const type = pick(TYPES);
    const form = /urlencoded/i.test(type);
    const email = pick(pick([GOOD, BAD, ...(form ? [] : [ODD])]));
    const fields = { email, ...pick(EXTRA) };
    const raw = random() < 0.1;
    const body = raw ? pick(['', '{', 'null', '"a@b.co"', '[1]']) : form ? new URLSearchParams(fields).toString() : JSON.stringify(fields);
    const sent = `seed ${seed}: ${type || 'no type'} ${body.slice(0, 120)}`;
    const ask = () => worker.fetch(new Request('https://heybelfy.test/api/waitlist', { method: 'POST', headers: { 'content-type': type }, body }), env);
    const res = await ask().catch((e) => assert.fail(`${sent} crashed: ${e.message}`));
    const known = form || /^(application\/json|multipart)/i.test(type);
    const wanted = !raw && known && !type.startsWith('multipart') && GOOD.includes(email) && !fields.website && !fields.note;
    const key = wanted ? email.trim().toLowerCase() : '';
    assert.deepEqual([...kept.keys()], wanted ? [key] : [], `${sent} saved the wrong thing`);
    if (wanted) assert.deepEqual(Object.keys(JSON.parse(kept.get(key))).sort(), ['confirmedAt', 'createdAt', 'email'], sent);
    assert.ok((form ? [303, 413] : [200, 400, 413, 415]).includes(res.status), `${sent} answered ${res.status}`);
    if (!known) assert.equal(res.status, 415, sent);
    if (wanted) assert.ok(form ? res.headers.get('location') === '/?sent=1#sent' : res.status === 200, `${sent} was saved but answered ${res.status}`);
    assert.equal(res.headers.get('x-content-type-options'), 'nosniff', sent);
    const first = JSON.stringify([...kept]);
    const again = await ask();
    assert.equal(again.status, res.status, `${sent} answered differently the second time, which tells a stranger who joined`);
    assert.equal(await again.text(), await res.text(), sent);
    assert.equal(JSON.stringify([...kept]), first, `${sent} was changed by asking twice`);
  }
});

test('property: one home on IPv6 shares one sign-up count however its address is written, and its neighbours do not', async () => {
  const groups = (random) => Array.from({ length: 8 }, () => (random() < 0.4 ? 0 : Math.floor(random() * 65536)));
  const long = (g) => g.map((n) => n.toString(16).padStart(4, '0')).join(':');
  const short = (g) => new URL(`http://[${long(g)}]`).hostname.slice(1, -1);
  const counted = async (ip) => {
    let seen;
    await worker.fetch(new Request('https://heybelfy.test/api/waitlist', { method: 'POST', headers: { 'cf-connecting-ip': ip } }), { SIGNUP_LIMITER: { limit: async ({ key }) => { seen = key; return { success: false }; } } });
    return seen;
  };
  for (let seed = 1; seed <= 400; seed++) {
    const random = rng(seed);
    const home = groups(random);
    const other = [...home.slice(0, 4), ...groups(random).slice(4)];
    const next = home.map((n, i) => (i === 3 ? n ^ 1 : n));
    const key = await counted(long(home));
    assert.equal(await counted(short(home)), key, `${long(home)} and ${short(home)}`);
    assert.equal(await counted(short(home).toUpperCase()), key, `${short(home)} in capitals`);
    assert.equal(await counted(short(other)), key, `${short(other)} is the same home as ${short(home)}`);
    assert.notEqual(await counted(short(next)), key, `${short(next)} is next door to ${short(home)}`);
  }
});
