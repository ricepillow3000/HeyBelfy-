import { afterEach, beforeEach, mock, test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import worker from '../worker.js';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const NOW = Date.parse('2026-12-26T12:00:00.000Z');
const GOOGLE = { GOOGLE_CLIENT_ID: 'practice-id', GOOGLE_CLIENT_SECRET: 'practice-secret' };
const PAT = { iss: 'https://accounts.google.com', aud: 'practice-id', exp: NOW / 1000 + 3600, email: 'patricia@gmail.com', email_verified: true };
const NO = '/?error=google#error';
const STUCK = '/?error=stuck#error';
let env;
let asked;
let answer;
let logged;
let nonce;
let looked;
let servers;
const list = () => Object.fromEntries([...env.WAITLIST.m].map(([k, v]) => [k, JSON.parse(v)]));
const reply = (claims) => () => Response.json({ id_token: ['e30', Buffer.from(JSON.stringify({ nonce, ...claims })).toString('base64url'), 'sig'].join('.') });

beforeEach(() => {
  mock.timers.enable({ apis: ['Date'], now: NOW });
  const m = new Map();
  env = { ...GOOGLE, WAITLIST: { m, get: async (k) => m.get(k) ?? null, put: async (k, v) => { m.set(k, v); } } };
  asked = [];
  looked = [];
  servers = () => Response.json({ Status: 0, Answer: [{ type: 15, data: '10 mail.b.co.' }] });
  logged = [];
  answer = reply(PAT);
  mock.method(globalThis, 'fetch', async (url, init) => {
    const { hostname, searchParams } = new URL(url);
    if (hostname === 'cloudflare-dns.com') { looked.push(searchParams.get('name')); return servers(); }
    asked.push({ url: String(url), init }); return answer();
  });
  mock.method(console, 'error', (...args) => logged.push(args.map(String).join(' ')));
});
afterEach(() => {
  mock.timers.reset();
  mock.restoreAll();
});

const go = async (path, init) => {
  const res = await worker.fetch(new Request(`https://heybelfy.test${path}`, init), env);
  return { status: res.status, to: res.headers.get('location'), allow: res.headers.get('allow') };
};
const state = async () => { nonce = new URL((await go('/api/google')).to).searchParams.get('state'); return nonce; };
const back = async (params) => go(`/api/google/back?${new URLSearchParams(params)}`);

test('John 2026-12-26 "Google button too": the button goes to Google and asks for the email and nothing else', async () => {
  const { status, to } = await go('/api/google');
  const url = new URL(to);
  assert.equal(status, 303);
  assert.equal(url.origin + url.pathname, 'https://accounts.google.com/o/oauth2/v2/auth');
  const { state: ticket, ...rest } = Object.fromEntries(url.searchParams);
  assert.deepEqual(rest, { client_id: 'practice-id', redirect_uri: 'https://heybelfy.com/api/google/back', response_type: 'code', scope: 'openid email', prompt: 'select_account', nonce: ticket });
  assert.ok(ticket.length > 40);
  assert.ok(!to.includes('practice-secret'));
  assert.deepEqual(list(), {});
  assert.equal(asked.length, 0);
});

test('coming back from Google puts the proven email on the list, with both times and no link email', async () => {
  const ticket = await state();
  mock.timers.setTime(NOW + 60_000);
  assert.deepEqual(await back({ code: 'abc', state: ticket }), { status: 303, to: '/?joined=1#joined', allow: null });
  assert.deepEqual(looked, ['gmail.com']);
  assert.deepEqual(list(), { 'patricia@gmail.com': { email: 'patricia@gmail.com', createdAt: '2026-12-26T12:00:00.000Z', confirmedAt: '2026-12-26T12:01:00.000Z' } });
  assert.equal(asked.length, 1);
  assert.equal(asked[0].url, 'https://oauth2.googleapis.com/token');
  assert.equal(asked[0].init.method, 'POST');
  assert.ok(asked[0].init.signal);
  assert.deepEqual(Object.fromEntries(asked[0].init.body), { client_id: 'practice-id', client_secret: 'practice-secret', code: 'abc', grant_type: 'authorization_code', redirect_uri: 'https://heybelfy.com/api/google/back' });
});

test('one Gmail inbox is one spot, whichever way they join, and the first times stay', async () => {
  env.WAITLIST.m.set('johnsmith@gmail.com', JSON.stringify({ email: 'john.smith@gmail.com', createdAt: 'then', confirmedAt: 'then' }));
  answer = reply({ ...PAT, email: 'John.Smith@gmail.com' });
  assert.equal((await back({ code: 'abc', state: await state() })).to, '/?joined=1#joined');
  assert.deepEqual(list(), { 'johnsmith@gmail.com': { email: 'john.smith@gmail.com', createdAt: 'then', confirmedAt: 'then' } });
});

test('Google only vouches for Gmail and for work or school accounts, so anyone else gets the link like everybody', async () => {
  const sent = [];
  env.RESEND_API_KEY = 're_practice';
  globalThis.fetch.mock.mockImplementation(async (url, init) => {
    const { hostname } = new URL(url);
    if (hostname === 'api.resend.com') { sent.push(JSON.parse(init.body).to); return Response.json({ id: 'x' }); }
    if (hostname === 'cloudflare-dns.com') return Response.json({ Status: 0, Answer: [{ type: 15, data: '10 mail.b.co.' }] });
    return answer();
  });
  answer = reply({ ...PAT, email: 'pat@b.co' });
  assert.equal((await back({ code: 'abc', state: await state() })).to, '/?sent=1#sent');
  assert.deepEqual(sent, ['pat@b.co']);
  assert.ok([...env.WAITLIST.m.keys()].every((k) => k.startsWith('sent:')));
  env.WAITLIST.m.clear();
  answer = reply({ ...PAT, email: 'pat@school.edu', hd: 'school.edu' });
  assert.equal((await back({ code: 'abc', state: await state() })).to, '/?joined=1#joined');
  assert.deepEqual(sent, ['pat@b.co']);
  assert.deepEqual(Object.keys(list()), ['pat@school.edu']);
});

test('an answer that is not surely from Google, for us, still fresh and about a proven email puts nobody on the list', async () => {
  const wrong = [{ iss: 'https://evil.co' }, { aud: 'someone-else' }, { aud: undefined }, { exp: NOW / 1000 - 1 }, { exp: undefined }, { email_verified: false }, { email_verified: 'true' }, { email_verified: undefined }, { email: undefined }, { nonce: 'other' }, { nonce: undefined }];
  for (const change of wrong) {
    answer = reply({ ...PAT, ...change });
    assert.equal((await back({ code: 'abc', state: await state() })).to, NO, JSON.stringify(change));
  }
  answer = reply({ ...PAT, email: 'x@mailinator.com' });
  assert.equal((await back({ code: 'abc', state: await state() })).to, '/?error=other#error');
  answer = () => Response.json({ error: 'invalid_grant' }, { status: 400 });
  assert.equal((await back({ code: 'abc', state: await state() })).to, NO);
  for (const odd of [() => Response.json({}), () => Response.json({ id_token: 'nope' }), () => new Response('<p>'), () => { throw new Error('secret patricia@gmail.com'); }]) {
    answer = odd;
    assert.equal((await back({ code: 'abc', state: await state() })).to, STUCK);
  }
  assert.deepEqual(list(), {});
  assert.doesNotMatch(logged.join('\n'), /patricia@|secret|abc/);
});

test('with a made-up, old or missing ticket, no code, or a no from the person, Google is never asked', async () => {
  const ticket = await state();
  for (const params of [{}, { code: 'abc' }, { state: ticket }, { code: 'abc', state: 'nope' }, { code: 'abc', state: `${ticket}x` }, { error: 'access_denied', state: ticket }]) assert.equal((await back(params)).to, NO, JSON.stringify(params));
  mock.timers.setTime(NOW + 25 * 3_600_000);
  assert.equal((await back({ code: 'abc', state: ticket })).to, NO);
  assert.equal(asked.length, 0);
  assert.deepEqual(list(), {});
});

test('with the Google keys missing or the list down, it says so kindly and saves nobody', async () => {
  const ticket = await state();
  env.WAITLIST.put = async () => { throw new Error('down'); };
  assert.equal((await back({ code: 'abc', state: ticket })).to, STUCK);
  for (const key of Object.keys(GOOGLE)) {
    const { [key]: gone, ...rest } = GOOGLE;
    env = { ...rest, WAITLIST: env.WAITLIST };
    assert.equal((await go('/api/google')).to, STUCK, gone);
    assert.equal((await back({ code: 'abc', state: ticket })).to, STUCK);
  }
  assert.deepEqual(list(), {});
});

test('a yes from Google still needs an email that can get mail, and a no from us says why instead of blaming Google', async () => {
  const none = () => Response.json({ Status: 0 });
  const trash = () => Response.json({ Status: 0, Answer: [{ type: 15, data: '10 mail.mailinator.com.' }] });
  const down = () => new Response('', { status: 500 });
  for (const [email, reads, code] of [['pat@school.edu', none, 'domain'], ['pat@school.edu', trash, 'other'], ['pat@school.edu', down, 'check'], ['abuse@school.edu', servers, 'other'], ['bob@gmail.com', servers, 'other']]) {
    servers = reads;
    answer = reply({ ...PAT, email, hd: 'school.edu' });
    assert.equal((await back({ code: 'abc', state: await state() })).to, `/?error=${code}#error`, `${email} ${code}`);
  }
  assert.deepEqual(list(), {});
});

test('a trip to Google uses one try, not two, and a page that hides our Google addresses in a picture or a frame uses none', async () => {
  let tries = 0;
  env.SIGNUP_LIMITER = { limit: async () => { tries += 1; return { success: true }; } };
  assert.equal((await back({ code: 'abc', state: await state() })).to, '/?joined=1#joined');
  assert.equal(tries, 1);
  for (const dest of ['image', 'iframe', 'empty']) for (const path of ['/api/google', '/api/google/back?code=abc']) assert.equal((await go(path, { headers: { 'sec-fetch-dest': dest } })).status, 403, `${dest} ${path}`);
  assert.equal(tries, 1);
  for (const path of ['/api/google', '/api/google/back']) assert.equal((await go(path, { headers: { 'sec-fetch-dest': 'document', 'sec-fetch-site': 'cross-site' } })).status, 303, path);
});

test('the two Google addresses only open, and coming back shares the tries per minute with the form', async () => {
  for (const path of ['/api/google', '/api/google/back']) assert.deepEqual(await go(path, { method: 'POST' }), { status: 405, to: null, allow: 'GET' });
  const keys = [];
  env.SIGNUP_LIMITER = { limit: async ({ key }) => { keys.push(key); return { success: false }; } };
  assert.equal((await go('/api/google/back?code=abc', { headers: { 'cf-connecting-ip': '1.2.3.4' } })).to, '/?error=busy#error');
  assert.deepEqual(keys, ['1.2.3.4']);
  assert.equal(asked.length, 0);
});

test('the button is a plain link in the join form with the G and the words Google asks for, and the page loads nothing from Google', () => {
  const html = read('index.html');
  const form = html.match(/<form class="waitlist"[\s\S]*?<\/form>/)[0];
  const [link] = form.match(/<a class="google" href="\/api\/google">.*?<\/a>/);
  assert.match(link, /<img src="img\/google-g\.png" alt="" width="20" height="20" decoding="async">Continue with Google<\/a>$/);
  const g = readFileSync(new URL('../img/google-g.png', import.meta.url));
  assert.deepEqual([g.toString('latin1', 1, 4), g.readUInt32BE(16), g.readUInt32BE(20)], ['PNG', 80, 80], "Google's own G, sharp on phones");
  assert.equal(existsSync(new URL('../img/google-g.svg', import.meta.url)), false, 'the old flat G is outdated, Google says no');
  assert.doesNotMatch(html + read('_headers'), /accounts\.google|gstatic|googleapis/);
  assert.match(read('app.js'), /\['google', \{ text: "Hmm, Google didn't say yes\. Want to type your email instead\?" \}\]/);
});
