import { afterEach, beforeEach, mock, test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash, createHmac } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import vm from 'node:vm';
import { RESEND_API_KEY, lastToken, lookup, mail } from './mail-lookup.mjs';
import worker from '../worker.js';
import { boot, flush, node } from './boot.mjs';

const read = (f) => (existsSync(new URL(`../${f}`, import.meta.url)) ? readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n') : '');
const HOUR = 3_600_000;
const ASKED = Date.parse('2026-12-25T12:00:00.000Z');
const CHECK_INBOX = { message: 'Check your inbox!' };
const OLD_LINK = "This link ran out or doesn't look right. Pop your email in again?";
const DOWN = "Hmm, something's stuck on our side. Give it a minute and try again?";
const SOON = "Hmm, we just tried that one. Give it a minute and try again?";
const QUOTA = "We're all out of emails today. Try again another day?";
const CROWD = "That's a lot of emails from one spot today. Try again tomorrow?";
const SENT_NOTE = 'almost there! we just emailed you a link. tap it to join. if it\'s not there, check spam or try tomorrow.';

let env;
let ttl;
let logged;
const people = () => Object.fromEntries([...env.WAITLIST.m].filter(([k]) => !k.startsWith('sent:')).map(([k, v]) => [k, JSON.parse(v)]));
const markers = () => [...env.WAITLIST.m.keys()].filter((k) => /^sent:(?!from:)/.test(k));

beforeEach(() => {
  mock.timers.enable({ apis: ['Date'], now: ASKED });
  const m = new Map();
  ttl = {};
  env = { RESEND_API_KEY, WAITLIST: { m, get: async (k) => m.get(k) ?? null, put: async (k, v, o) => { m.set(k, v); ttl[k] = o?.expirationTtl; } } };
  logged = [];
  for (const level of ['log', 'info', 'warn', 'error', 'debug']) mock.method(console, level, (...args) => logged.push(args.map(String).join(' ')));
});
afterEach(() => {
  mock.timers.reset();
  mock.restoreAll();
  lookup.asked.length = 0;
  mail.sent.length = 0;
  mail.answer = null;
});

const ask = (path, body, { form = false, headers = {} } = {}) => worker.fetch(new Request(`https://heybelfy.test${path}`, {
  method: 'POST',
  headers: { 'content-type': form ? 'application/x-www-form-urlencoded' : 'application/json', ...headers },
  body: form ? new URLSearchParams(body).toString() : JSON.stringify(body),
}), env);
const join = async (email, options) => {
  const res = await ask('/api/waitlist', { email }, options);
  return { status: res.status, location: res.headers.get('location'), body: await res.text() };
};
const yes = async (token) => {
  const res = await ask('/api/confirm', { token });
  return { status: res.status, ...(await res.json()) };
};
const b64 = (text) => Buffer.from(text).toString('base64url');

test('asking to join sends one email and puts nobody on the list, and the yes puts them on with both times', async () => {
  assert.deepEqual(await join('Pat@B.co'), { status: 200, location: null, body: JSON.stringify(CHECK_INBOX) });
  assert.equal(mail.sent.length, 1);
  assert.deepEqual(people(), {});
  mock.timers.setTime(ASKED + HOUR);
  assert.equal((await yes(lastToken())).status, 200);
  assert.deepEqual(people(), { 'pat@b.co': { email: 'pat@b.co', createdAt: '2026-12-25T12:00:00.000Z', confirmedAt: '2026-12-25T13:00:00.000Z' } });
});

test('the email is short, comes from Belfy, and goes to Resend with the key and a time limit', async () => {
  await join('pat@b.co');
  const [{ url, init, body }] = mail.sent;
  assert.equal(url, 'https://api.resend.com/emails');
  assert.equal(init.method, 'POST');
  assert.equal(init.headers.authorization, `Bearer ${RESEND_API_KEY}`);
  assert.match(init.headers['user-agent'], /heybelfy/, 'Resend turns away a call with no name on it');
  assert.ok(init.signal instanceof AbortSignal);
  assert.deepEqual(Object.keys(body).sort(), ['from', 'html', 'subject', 'text', 'to']);
  assert.deepEqual([body.from, body.to, body.subject], ['Belfy <hello@heybelfy.com>', 'pat@b.co', 'Is this your email?']);
  const link = `https://heybelfy.com/confirm.html#${lastToken()}`;
  for (const part of ['Hi! Someone used this email to join the HeyBelfy waitlist. If it was you, tap below and say yes. Belfy is still being built.', 'confirm my email', 'Not you? Ignore this.', link]) {
    assert.ok(body.text.includes(part), `text: ${part}`);
    assert.ok(body.html.includes(part), `html: ${part}`);
  }
  assert.ok(body.html.includes(`<a href="${link}">confirm my email</a>`));
});

test('the answer and the email are the same whether or not the person is already on the list', async () => {
  const fresh = await join('pat@b.co');
  const words = mail.sent[0].body;
  env.WAITLIST.m.clear();
  env.WAITLIST.m.set('pat@b.co', JSON.stringify({ email: 'pat@b.co', createdAt: 'x', confirmedAt: 'y' }));
  assert.deepEqual(await join('pat@b.co'), fresh);
  assert.deepEqual(mail.sent[1].body, words);
});

test('a link that was changed, made up, signed for something else or is 25 hours old is refused, and one from 23 hours ago still works', async () => {
  await join('pat@b.co');
  const token = lastToken();
  const [payload, mark] = token.split('.');
  const swapped = b64(JSON.stringify({ email: 'eve@b.co', at: ASKED }));
  const plain = createHash('sha256').update(payload).digest('base64url');
  const bad = [undefined, null, 7, {}, '', '.', 'nope', payload, `${payload}.`, `.${mark}`, `${swapped}.${mark}`, `${payload}.${plain}`, `${payload}.${mark.startsWith('A') ? 'B' : 'A'}${mark.slice(1)}`];
  for (const wrong of bad) assert.deepEqual(await yes(wrong), { status: 400, error: OLD_LINK }, JSON.stringify(wrong));
  mock.timers.setTime(ASKED + 25 * HOUR);
  assert.deepEqual(await yes(token), { status: 400, error: OLD_LINK });
  assert.deepEqual(people(), {});
  mock.timers.setTime(ASKED + 23 * HOUR);
  assert.equal((await yes(token)).status, 200);
});

test('a link signed with another key is refused', async () => {
  await join('pat@b.co');
  env.RESEND_API_KEY = 're_other';
  assert.deepEqual(await yes(lastToken()), { status: 400, error: OLD_LINK });
  assert.deepEqual(people(), {});
});

test('saying yes twice is fine and keeps the first times', async () => {
  await join('pat@b.co');
  const first = await yes(lastToken());
  const saved = people();
  mock.timers.setTime(ASKED + 2 * HOUR);
  assert.deepEqual(await yes(lastToken()), first);
  assert.deepEqual(people(), saved);
});

test('someone saved before this change keeps their join time and gains the yes, under the tidy key or the email they typed, with no second entry', async () => {
  for (const [key, typed] of [['johnsmith@gmail.com', 'john.smith@gmail.com'], ['john.smith@gmail.com', 'john.smith@gmail.com']]) {
    env.WAITLIST.m.clear();
    env.WAITLIST.m.set(key, JSON.stringify({ email: 'john.smith@gmail.com', createdAt: '2026-12-08T09:00:00.000Z' }));
    await join(typed);
    await yes(lastToken());
    assert.deepEqual(people(), { [key]: { email: 'john.smith@gmail.com', createdAt: '2026-12-08T09:00:00.000Z', confirmedAt: '2026-12-25T12:00:00.000Z' } }, key);
  }
});

test('a list entry that got damaged is mended by the yes, and a good one is never lost', async () => {
  for (const damaged of ['not json', '[]', '5', '{}']) {
    env.WAITLIST.m.clear();
    env.WAITLIST.m.set('pat@b.co', damaged);
    await join('pat@b.co');
    assert.equal((await yes(lastToken())).status, 200, damaged);
    assert.deepEqual(people(), { 'pat@b.co': { email: 'pat@b.co', createdAt: '2026-12-25T12:00:00.000Z', confirmedAt: '2026-12-25T12:00:00.000Z' } }, damaged);
  }
});

test('when Resend is down, says no or takes too long, nothing is saved, the person hears so, and they can try again', async () => {
  const broken = {
    500: () => Response.json({ name: 'internal_server_error', message: 'pat@b.co' }, { status: 500 }),
    403: () => Response.json({ name: 'invalid_api_key' }, { status: 403 }),
    429: () => Response.json({ name: 'rate_limit_exceeded' }, { status: 429 }),
    'not json': () => new Response('<html>pat@b.co', { status: 502 }),
    offline: () => { throw new TypeError('pat@b.co'); },
    slow: () => { throw new DOMException('late', 'TimeoutError'); },
  };
  for (const [name, answer] of Object.entries(broken)) {
    mail.answer = answer;
    assert.deepEqual(await join('pat@b.co'), { status: 503, location: null, body: JSON.stringify({ error: DOWN }) }, name);
    assert.match((await join('pat@b.co', { form: true })).location, /^\/\?error=stuck\b/, name);
    assert.equal(env.WAITLIST.m.size, 0, name);
  }
  assert.match(logged.join('\n'), /500 internal_server_error/);
  assert.match(logged.join('\n'), /TimeoutError/);
  mail.answer = null;
  assert.equal((await join('pat@b.co')).status, 200);
});

test('when the emails for the day or the month are used up, it says to try another day and saves nothing', async () => {
  for (const name of ['daily_quota_exceeded', 'monthly_quota_exceeded']) {
    mail.answer = () => Response.json({ name }, { status: 429 });
    assert.deepEqual(await join('pat@b.co'), { status: 503, location: null, body: JSON.stringify({ error: QUOTA }) });
    assert.match((await join('pat@b.co', { form: true })).location, /^\/\?error=quota\b/);
    assert.equal(env.WAITLIST.m.size, 0);
  }
});

test('with no key set, nothing is sent, saved or confirmed', async () => {
  await join('pat@b.co');
  const token = lastToken();
  env.WAITLIST.m.clear();
  for (const missing of [undefined, '']) {
    env.RESEND_API_KEY = missing;
    assert.deepEqual(await join('pat@b.co'), { status: 503, location: null, body: JSON.stringify({ error: DOWN }) });
    const res = await yes(token);
    assert.equal(res.status, 503);
    assert.ok(res.error);
  }
  assert.equal(mail.sent.length, 1);
  assert.equal(env.WAITLIST.m.size, 0);
});

test('when the list storage breaks, both routes answer kindly, and the log never holds what broke', async () => {
  await join('pat@b.co');
  const token = lastToken();
  const { m, get, put } = env.WAITLIST;
  m.clear();
  const broken = async (k) => { throw new Error(`KV failed for ${k} pat@b.co`); };
  env.WAITLIST = { m, get: broken, put };
  assert.deepEqual(await join('pat@b.co'), { status: 503, location: null, body: JSON.stringify({ error: DOWN }) });
  assert.equal((await join('pat@b.co', { form: true })).location, '/?error=stuck#error');
  assert.deepEqual(await yes(token), { status: 503, error: DOWN });
  env.WAITLIST = { m, get, put: broken };
  assert.deepEqual(await join('pat@b.co'), { status: 200, location: null, body: JSON.stringify(CHECK_INBOX) }, 'the email did go out, so say so');
  assert.deepEqual(await yes(token), { status: 503, error: DOWN });
  assert.equal(m.size, 0);
  assert.doesNotMatch(logged.join(), /pat@/);
});

test('a second ask for the same inbox within a day sends nothing and answers the same, however the email is dressed up', async () => {
  for (const [first, ...rest] of [['pat+one@b.co', 'pat@b.co', 'PAT+two@b.co'], ['john.smith@gmail.com', 'johnsmith+x@googlemail.com']]) {
    mail.sent.length = 0;
    const answer = await join(first);
    for (const email of rest) assert.deepEqual(await join(email), answer, email);
    assert.equal(mail.sent.length, 1, first);
  }
});

test('the day marker is a scrambled code with nothing readable in it, and it goes away by itself after a day', async () => {
  await join('pat+one@b.co');
  const marker = `sent:${createHash('sha256').update('pat@b.co').digest('hex')}`;
  assert.deepEqual(markers(), [marker]);
  assert.equal(env.WAITLIST.m.get(marker), '1');
  assert.equal(ttl[marker], 86400);
});

test('John 2026-12-26, no trolling: one connection gets 10 emails sent a day, then a kind no, while everyone else can still join', async () => {
  const from = (ip) => ({ headers: { 'cf-connecting-ip': ip } });
  for (let i = 0; i < 10; i += 1) assert.equal((await join(`troll${i}@b.co`, from('1.2.3.4'))).status, 200, i);
  assert.deepEqual(await join('troll10@b.co', from('1.2.3.4')), { status: 429, location: null, body: JSON.stringify({ error: CROWD }) });
  assert.equal((await join('troll11@b.co', { form: true, ...from('1.2.3.4') })).location, '/?error=crowd#error');
  assert.equal((await join('troll0@b.co', from('1.2.3.4'))).status, 200, 'an inbox that has its link still hears so');
  assert.equal(mail.sent.length, 10);
  assert.equal((await join('pat@b.co', from('5.6.7.8'))).status, 200);
  for (let i = 0; i < 10; i += 1) await join(`six${i}@b.co`, from(`2001:db8:1:2::${i}`));
  assert.equal((await join('six10@b.co', from('2001:db8:1:2:9:9:9:9'))).status, 429, 'one home on the newer kind of address counts as one');
  assert.equal((await join('six11@b.co', from('2001:db8:1:ff::1'))).status, 429, 'a home often gets many small networks, and they all count as one');
  assert.equal((await join('six12@b.co', from('2001:db8:1:102::1'))).status, 200, 'the neighbours are someone else');
  mock.timers.setTime(ASKED + 13 * HOUR);
  assert.equal((await join('pal@b.co', from('1.2.3.4'))).status, 200, 'the count starts over at midnight, when Resend starts over too');
  assert.match(read('app.js'), new RegExp(`\\['crowd', \\{ text: "${CROWD.replace(/[?.]/g, '\\$&')}" \\}\\]`));
});

test('asking many times at once does not beat the daily count: two emails a minute from one connection, then a kind wait', async () => {
  const left = {};
  env.SPOT_LIMITER = { limit: async ({ key }) => { left[key] = (left[key] ?? 2) - 1; return { success: left[key] >= 0 }; } };
  const ip = { headers: { 'cf-connecting-ip': '1.2.3.4' } };
  const all = await Promise.all(['a', 'b', 'c', 'd', 'e'].map((name) => join(`${name}@b.co`, ip)));
  assert.deepEqual(all.map(({ status }) => status).sort(), [200, 200, 429, 429, 429]);
  assert.equal(mail.sent.length, 2);
  assert.equal((await join('f@b.co', { form: true, ...ip })).location, '/?error=busy#error');
  assert.match(read('wrangler.toml'), /\[\[ratelimits\]\]\nname = "SPOT_LIMITER"\nnamespace_id = "1003"\nsimple = \{ limit = 2, period = 60 \}/);
});

test('the count for a connection is a scrambled code nobody can work back to an address, it goes away after a day, and a failed email does not count', async () => {
  mail.answer = () => Response.json({ name: 'internal_server_error' }, { status: 500 });
  await join('pat@b.co', { headers: { 'cf-connecting-ip': '1.2.3.4' } });
  assert.equal(env.WAITLIST.m.size, 0);
  mail.answer = null;
  await join('pat@b.co', { headers: { 'cf-connecting-ip': '1.2.3.4' } });
  const spot = `sent:from:${createHmac('sha256', RESEND_API_KEY).update('from:2026-12-25:1.2.3.4').digest('hex')}`;
  assert.equal(env.WAITLIST.m.get(spot), '1');
  assert.equal(ttl[spot], 86400);
  assert.deepEqual(people(), {});
});

test('a second ask in the same minute never claims an email that may not be there, even right after a failed one', async () => {
  const keys = [];
  env.EMAIL_LIMITER = { limit: async ({ key }) => ({ success: keys.push(key) === 1 }) };
  mail.answer = () => Response.json({ name: 'internal_server_error' }, { status: 500 });
  assert.equal((await join('pat@b.co')).status, 503);
  mail.answer = null;
  assert.deepEqual(await join('pat+x@b.co'), { status: 429, location: null, body: JSON.stringify({ error: SOON }) });
  assert.equal((await join('pat@b.co', { form: true })).location, '/?error=soon#error');
  assert.equal(new Set(keys).size, 1);
  assert.equal(mail.sent.length, 1);
  assert.match(read('wrangler.toml'), /\[\[ratelimits\]\]\nname = "EMAIL_LIMITER"\nnamespace_id = "1002"\nsimple = \{ limit = 1, period = 60 \}/);
});

test('the trap field sends nothing and answers like a real ask', async () => {
  const real = await join('pat@b.co');
  const bot = await ask('/api/waitlist', { email: 'bot@b.co', website: 'http://spam' });
  assert.deepEqual([bot.status, await bot.text()], [real.status, real.body]);
  assert.equal(mail.sent.length, 1);
});

test('the yes has the same guards as the sign-up', async () => {
  const send = (init) => worker.fetch(new Request('https://heybelfy.test/api/confirm', init), env);
  const jsonType = { 'content-type': 'application/json' };
  assert.equal((await send({})).status, 405);
  assert.equal((await ask('/api/confirm', { token: 'x' }, { headers: { 'sec-fetch-site': 'cross-site' } })).status, 403);
  assert.equal((await ask('/api/confirm', { token: 'x'.repeat(5000) })).status, 413);
  assert.equal((await send({ method: 'POST', headers: { 'content-type': 'text/plain' }, body: 'x' })).status, 415);
  for (const body of ['', '{', 'null', '7']) assert.equal((await send({ method: 'POST', headers: jsonType, body })).status, 400, body);
  env.SIGNUP_LIMITER = { limit: async () => ({ success: false }) };
  const busy = await ask('/api/confirm', { token: 'x' });
  assert.equal(busy.status, 429);
  assert.equal(busy.headers.get('x-content-type-options'), 'nosniff');
  assert.equal(busy.headers.get('cache-control'), 'no-store');
});

test('no email, link or key ever reaches the logs', async () => {
  await join('secretpat@b.co');
  const token = lastToken();
  await yes(token);
  await yes(`${token}x`);
  for (const answer of [() => Response.json({ name: 'validation_error', message: 'secretpat@b.co' }, { status: 422 }), () => { throw new Error('secretpat@b.co'); }]) {
    env.WAITLIST.m.clear();
    mail.answer = answer;
    await join('secretpat@b.co');
  }
  assert.equal(logged.length, 2);
  for (const line of logged) for (const secret of ['secretpat', token.slice(0, 12), RESEND_API_KEY]) assert.ok(!line.includes(secret), line);
});

const confirmPage = ({ hash = '#abc.def', fetch } = {}) => {
  const button = node({ hidden: true });
  const note = node({ textContent: '' });
  const went = [];
  const calls = [];
  vm.runInNewContext(read('confirm.js'), {
    location: { hash, replace: (to) => went.push(to) },
    document: { querySelector: (sel) => (sel === '.form-note' ? note : button) },
    fetch: async (...args) => { calls.push(args); return fetch(); },
  });
  return { button, note, went, calls };
};

test('opening the link page asks for nothing and changes nothing: only the button does', async () => {
  const page = confirmPage({ fetch: () => ({ ok: true }) });
  await flush();
  assert.equal(page.calls.length, 0);
  assert.equal(page.button.hidden, false);
  page.button.fire('click');
  await flush();
  assert.deepEqual(page.calls.map(([url, init]) => [url, init.method, init.headers['content-type'], init.body]), [['/api/confirm', 'POST', 'application/json', '{"token":"abc.def"}']]);
  assert.deepEqual(page.went, ['/?joined=1']);
});

test('a link that ran out, or a lost connection, says so on the page and lets them press again', async () => {
  const old = confirmPage({ fetch: () => ({ ok: false, json: async () => ({ error: OLD_LINK }) }) });
  old.button.fire('click');
  await flush();
  assert.deepEqual([old.note.textContent, old.note.dataset.state, old.button.disabled, old.went.length], [OLD_LINK, 'error', false, 0]);
  const lost = confirmPage({ fetch: () => { throw new TypeError('offline'); } });
  lost.button.fire('click');
  await flush();
  assert.match(lost.note.textContent, /didn't go through/);
  assert.equal(lost.button.disabled, false);
});

test('the link page looks like the other small pages, is kept out of search, and helps people with no JavaScript', () => {
  const page = read('confirm.html');
  assert.match(page, /^<!doctype html>\n<html lang="en">/);
  assert.match(page, /<meta name="robots" content="noindex">/);
  assert.match(page, /<link rel="stylesheet" href="style\.css">/);
  assert.match(page, /<main id="top" class="legal">\s*<div class="window">\s*<div class="window-bar">/);
  assert.deepEqual(page.match(/<script[^>]*>/g), ['<script src="pin.js">', '<script src="confirm.js" defer>']);
  assert.equal(page.match(/<button/g).length, 1);
  assert.match(page, /<button class="bevel button button-main" type="button" hidden>yes, that&#39;s me<\/button>/);
  assert.doesNotMatch(page, /#email|>join</, 'one yes button, no join button');
  assert.match(read('style.css'), /\n\.legal \.button\[hidden\]\{display:none\}/, 'with no JavaScript there is no dead button');
  assert.match(page, /<p class="form-note" role="status" aria-live="polite"><\/p>/);
  assert.match(page, /<noscript><p>[^\n]*mailto:hello@heybelfy\.com[^\n]*<\/noscript>/);
  assert.match(page, /<a class="bevel button button-soft" href="\/">back home<\/a>/);
  assert.doesNotMatch(page, /<!--|<form|\son[a-z]+=|[\u2014\u2013]/);
});

const machinePieces = () => {
  const pulsed = [];
  const spy = (name) => node({ classList: { add: (c) => pulsed.push(`${name} ${c}`), remove() {}, contains: () => false, toggle() {} } });
  return { pulsed, pieces: { '.time-machine': spy('machine'), '.win-logo': spy('belfy') } };
};

test('after the form the page says to check the inbox, with no joined day, hop or cheer yet', async () => {
  const { pulsed, pieces } = machinePieces();
  const page = boot({ pieces, fetch: async () => ({ ok: true, json: async () => CHECK_INBOX }) });
  page.form.fire('submit');
  await flush();
  assert.deepEqual([page.formNote.textContent, page.formNote.dataset.state], [SENT_NOTE, 'ok']);
  assert.equal(page.form.resets, 1);
  assert.deepEqual(page.storage, {});
  assert.deepEqual(pulsed, []);
  assert.equal(boot({ search: '?sent=1' }).formNote.textContent, SENT_NOTE);
});

test('coming back after the yes is when the joined day, the hop and the cheer happen', () => {
  const { pulsed, pieces } = machinePieces();
  const page = boot({ pieces, search: '?joined=1', extra: { Date } });
  assert.match(page.formNote.textContent, /^you're in!/);
  assert.equal(page.storage['heybelfy-joined'], '2026-12-25T12:00:00.000Z');
  assert.deepEqual(pulsed, ['machine hop', 'belfy poked']);
  const kept = boot({ search: '?joined=1', extra: { Date }, storage: { 'heybelfy-joined': '2026-12-20T12:00:00.000Z' } });
  assert.equal(kept.storage['heybelfy-joined'], '2026-12-20T12:00:00.000Z');
});

test('with no JavaScript the plain form still ends in words: a hidden note the address points at', async () => {
  const html = read('index.html');
  for (const [address, state] of [[(await join('pat@b.co', { form: true })).location, 'ok'], [(await join('nope', { form: true })).location, 'error'], ['/?joined=1#joined', 'ok']]) {
    const id = new URL(address, 'https://heybelfy.test').hash.slice(1);
    assert.match(html, new RegExp(`<noscript>.*<p class="form-note" id="${id}" data-state="${state}">[^<]+</p>.*</noscript>`), address);
  }
  assert.match(read('style.css'), /noscript \.form-note:not\(:target\)\{display:none\}/);
});
