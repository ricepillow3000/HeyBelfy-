import { afterEach, test } from 'node:test';
import assert from 'node:assert/strict';
import { lookup, sayingYes } from './mail-lookup.mjs';
import site from '../worker.js';
import { boot, node } from './boot.mjs';

const worker = sayingYes(site);

const BAD = "Hmm, that email doesn't look quite right. Is the @ or the dot missing?";
const OTHER = "Hmm, we can't use that one. Got another email you check?";
const NO_MAIL = "Hmm, the part after the @ can't get mail. Is it spelled right?";
const CHECK = "Hmm, we couldn't check that email just now. Give it a minute and try again?";

const join = async (email, { form = false, saved = new Map() } = {}) => {
  const WAITLIST = { get: async (k) => saved.get(k) ?? null, put: async (k, v) => { saved.set(k, v); } };
  const res = await worker.fetch(new Request('https://heybelfy.test/api/waitlist', {
    method: 'POST',
    headers: { 'content-type': form ? 'application/x-www-form-urlencoded' : 'application/json' },
    body: form ? new URLSearchParams({ email }).toString() : JSON.stringify({ email }),
  }), { WAITLIST });
  return { status: res.status, location: res.headers.get('location'), error: form ? undefined : (await res.json()).error, saved };
};

const refused = async (email, status, error, code) => {
  const page = await join(email);
  assert.deepEqual([page.status, page.error, page.saved.size], [status, error, 0], email);
  const form = await join(email, { form: true });
  assert.deepEqual([form.status, form.location, form.saved.size], [303, `/?error=${code}#error`, 0], email);
};

const welcomed = async (email) => assert.deepEqual([(await join(email)).status, email], [200, email]);

const answers = (...list) => {
  let turn = 0;
  lookup.answer = async () => list[turn++ % list.length]();
};
const mail = (data) => () => Response.json({ Status: 0, Answer: [{ type: 15, data }] });
const status = (Status) => () => Response.json({ Status });
const down = () => { throw new TypeError('network'); };

afterEach(() => { lookup.asked.length = 0; lookup.answer = null; });

test('a name part that no mail service allows is refused before any lookup', async () => {
  for (const email of ['.pat@b.co', 'pat.@b.co', '.@b.co', '-@b.co', '%@b.co', '____@b.co', `${'l'.repeat(65)}@b.co`, 'pat@-b.co', 'pat@b-.co', 'a@b.co/x', 'a@b.xn--']) await refused(email, 400, BAD, 'email');
  assert.equal(lookup.asked.length, 0);
});

test('real people with less common names and domains get in', async () => {
  for (const email of ["o'brien@outlook.com", 'pat&sam@b.co', 'pat/home@b.co', 'pat=x@b.co', 'pat!@b.co', 'pat~x@b.co', '_pat_@b.co', 'a@b.co', '7@b.co', `${'l'.repeat(64)}@b.co`, 'pat@b.xn--p1ai', 'pat@xn--mnchen-3ya.de']) await welcomed(email);
});

test('a Gmail name Google would never give out is refused before any lookup', async () => {
  for (const email of ['abc@gmail.com', 'a.b.c.d.e@gmail.com', 'john_smith@gmail.com', "o'brien@gmail.com", `${'j'.repeat(31)}@gmail.com`, 'abc+longer@googlemail.com', '+longer@gmail.com']) await refused(email, 400, OTHER, 'other');
  assert.equal(lookup.asked.length, 0);
  for (const email of ['abcdef@gmail.com', `${'j'.repeat(30)}@gmail.com`, 'a.b.c.d.e.f+x_y@gmail.com', 'abc@outlook.com']) await welcomed(email);
});

test('one Gmail inbox is one person however it is typed, and the typed email is what we keep', async () => {
  const saved = new Map();
  for (const email of ['John.Smith+belfy@gmail.com', 'johnsmith@gmail.com', 'j.o.h.n.smith@gmail.com', 'johnsmith@googlemail.com']) assert.equal((await join(email, { saved })).status, 200);
  assert.deepEqual([...saved.keys()], ['johnsmith@gmail.com']);
  assert.equal(JSON.parse(saved.get('johnsmith@gmail.com')).email, 'john.smith+belfy@gmail.com');
});

test('dots and plus tags still count as different people outside Gmail', async () => {
  const saved = new Map();
  for (const email of ['pat.lee@b.co', 'patlee@b.co', 'patlee+1@b.co']) await join(email, { saved });
  assert.deepEqual([...saved.keys()], ['pat.lee@b.co', 'patlee@b.co', 'patlee+1@b.co']);
});

test('someone already saved under the email they typed is not saved again', async () => {
  const old = JSON.stringify({ email: 'john.smith@gmail.com', createdAt: 'then', confirmedAt: 'then' });
  const saved = new Map([['john.smith@gmail.com', old]]);
  assert.equal((await join('john.smith@gmail.com', { saved })).status, 200);
  assert.deepEqual([...saved], [['john.smith@gmail.com', old]]);
});

test('a slip in a big mail name gets the right name back, with no lookup', async () => {
  const slips = {
    'gmail.com': ['gmial.com', 'gmai.com', 'gamil.com', 'gnail.com', 'gmaol.com', 'gmsil.com'],
    'hotmail.com': ['hotmial.com', 'hotmai.com'],
    'outlook.com': ['outloo.com', 'outlook.co', 'outloook.com', 'outlook.cm'],
    'icloud.com': ['iclod.com', 'icloud.co', 'iclud.com'],
  };
  for (const [host, typos] of Object.entries(slips)) for (const typo of typos) await refused(`patsmith@${typo}`, 400, `Hmm, did you mean ${host}?`, 'domain');
  assert.equal(lookup.asked.length, 0);
});

test('real mail services that look like a slip or a throwaway get in', async () => {
  for (const host of ['gmx.com', 'ymail.com', 'mail.com', 'email.com', 'hotmail.co.uk', 'yahoo.co.uk', 'outlook.fr', 'me.com', 'mac.com', '33mail.com', 'duck.com', 'privaterelay.appleid.com', 'notmailinator.com']) await welcomed(`patsmith@${host}`);
});

test('a throwaway inbox is refused by name, under any subdomain, with no lookup', async () => {
  for (const host of ['mailinator.com', 'temp-mail.io', 'tempmailo.com', 'minuteinbox.com', 'inboxkitten.com', 'anything.mailinator.com', 'guerrillamail.com', 'guerrillamailblock.com', 'sharklasers.com', 'grr.la', 'spam4.me', 'yopmail.com', 'yopmail.fr', 'guerrillamail.info', 'guerrillamail.net', 'guerrillamail.org', 'guerrillamail.biz', 'guerrillamail.de', 'pokemail.net', 'trashmail.de', 'mailinator.net', 'binkmail.com', '1secmail.com', 'getairmail.com', 'emailfake.com', 'mailcatch.com', 'temp-mail.org', 'tempmail.com', 'throwawaymail.com', 'trashmail.com', 'getnada.com', 'maildrop.cc', 'dispostable.com', 'mailnesia.com', 'tempr.email', 'emailondeck.com', 'mintemail.com', 'mail.tm']) await refused(`pat@${host}`, 400, OTHER, 'other');
  assert.equal(lookup.asked.length, 0);
});

test('a new name for a throwaway inbox is caught by the mail server it uses, and shared servers are fine', async () => {
  for (const server of ['0 mail.guerrillamail.com.', '1 Mail2.Mailinator.com.', '10 mx.discard.email.']) {
    answers(mail(server));
    await refused('pat@brand-new-name.co', 400, OTHER, 'other');
  }
  for (const server of ['10 aspmx.l.google.com.', '15 amir.mx.cloudflare.net.', '10 mail.protonmail.ch.', '10 mx.yandex.net.']) {
    answers(mail(server));
    await welcomed('pat@small-shop.co');
  }
});

test('a name that is never a person is refused, and a small team can still use admin, info or hello', async () => {
  for (const name of ['noreply', 'No-Reply', 'postmaster', 'mailer-daemon', 'abuse', 'noreply+x', 'no.reply', 'no_reply', 'donotreply', 'do-not-reply']) await refused(`${name}@b.co`, 400, OTHER, 'other');
  await refused('no.reply@gmail.com', 400, OTHER, 'other');
  assert.equal(lookup.asked.length, 0);
  for (const name of ['admin', 'info', 'hello', 'abuseless']) await welcomed(`${name}@b.co`);
});

test('John 2026-12-26 "they cant type like bad words": a rude email is refused before any lookup, also with dots, numbers for letters or a rude domain', async () => {
  for (const email of ['fuckyou@outlook.com', 'go.fuck.yourself@gmail.com', 'f.u.c.k@b.co', 'fuck123@b.co', 'sh1t@b.co', 'big_shit@b.co', 'holyshit99@gmail.com', 'yourabitch@b.co', 'b1tch@b.co', 'a55hole@b.co', 'the-asshole@b.co', 'cunt@b.co', 'slut_4_u@b.co', 'hitler1945@b.co', 'pat+penis@b.co', 'pat@fuckoff.com', 'pat@mail.porn.co', 'f_u_c_k@b.co', 's-h-i-t@b.co', 'fuuuck@b.co', 'shithead@b.co', 'sh1thead@b.co', 'pieceofshit@b.co', 'dickface@b.co', 'dumbass@b.co', 'suckmydick@b.co', 'bigboobs@b.co', 'sexygirl69@b.co', 'pornhub@b.co', 'retarded@b.co']) await refused(email, 400, OTHER, 'other');
  assert.equal(lookup.asked.length, 0);
});

test('a real name or place with a rude word hiding inside still gets in', async () => {
  for (const email of ['ishita.patel@b.co', 'shital@b.co', 'slutsky@b.co', 'wankhede@b.co', 'supaporn@b.co', 'hancock@b.co', 'cockburn@b.co', 'dick.vandyke@b.co', 'jeff.uckerman@b.co', 'jeff.uckerman@gmail.com', 'nazir@b.co', 'cassandra55@b.co', 'draper@b.co', 'penistone@b.co', 'fukuda@b.co', 'niggemann@b.co', 'bitcham@b.co', 'j.k.rowling@b.co', 'magna.cum.laude@b.co', 'pat@scunthorpe.co', 'pat@essex.ac.uk', 'shi78@b.co', 'wei.shi75@b.co', 'joseph.nigg42@b.co', 'as55@b.co', 'john.455@b.co', '4290556455@qq.com', 'pat@455.com', 'dipshita.dhar@b.co', 'whitler@b.co', 'faggotter@b.co', 'babitch@b.co', 'lubitch@b.co', 'bitchell@b.co', 'koeniggabriel@b.co', 'pat@koeniggalerie.com', 'pat@bitchute.com', 'pat@rabbitchannel.co']) await welcomed(email);
});

test('one good second answer lets the person in', async () => {
  for (const first of [status(2), status(5), down]) {
    answers(first, mail('10 mail.b.co.'));
    await welcomed('pat@b.co');
  }
});

test('a lookup that fails twice saves nothing, asks for another try and never blames the spelling, always at the same place', async () => {
  for (const pair of [[down], [status(5)], [status(2)], [status(2), down]]) {
    lookup.asked.length = 0;
    answers(...pair);
    await refused('pat@b.co', 503, CHECK, 'check');
    assert.equal(lookup.asked.length, 4, 'two tries for each of the two joins');
    assert.deepEqual([...new Set(lookup.asked.map(({ url }) => url.href))], ['https://cloudflare-dns.com/dns-query?name=b.co&type=MX']);
  }
});

test('a mail server with no real name cannot get mail', async () => {
  for (const server of ['0 .', '0 localhost.', '300 ~.', '10 1.2.3.4.', '10 127.0.0.1.']) {
    answers(mail(server));
    await refused('pat@b.co', 400, NO_MAIL, 'domain');
  }
});

test('without the page script the page says why, and marks the field only when the email needs changing', () => {
  for (const [code, text, marked] of [['other', OTHER, 'true'], ['check', CHECK, undefined]]) {
    const attrs = {};
    const email = node({ setAttribute(k, v) { attrs[k] = v; } });
    const note = node({ textContent: '' });
    boot({ search: `?error=${code}`, lists: { '.waitlist': [node({ email, querySelector: (sel) => (sel === '.form-note' ? note : node()) })] } });
    assert.deepEqual([note.textContent, note.dataset.state, attrs['aria-invalid']], [text, 'error', marked], code);
  }
});
