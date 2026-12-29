import { afterEach, test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { lookup, sayingYes } from './mail-lookup.mjs';
import site from '../worker.js';
import { boot, node } from './boot.mjs';

const worker = sayingYes(site);

const NO_MAIL = "Hmm, the part after the @ can't get mail. Is it spelled right?";
const shipped = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');

const join = async (body, form = false) => {
  const saved = new Map();
  const WAITLIST = { get: async (k) => saved.get(k) ?? null, put: async (k, v) => { saved.set(k, v); } };
  const res = await worker.fetch(new Request('https://heybelfy.test/api/waitlist', {
    method: 'POST',
    headers: { 'content-type': form ? 'application/x-www-form-urlencoded' : 'application/json' },
    body: form ? new URLSearchParams(body).toString() : JSON.stringify(body),
  }), { WAITLIST });
  return { res, saved: [...saved.keys()] };
};

afterEach(() => { lookup.asked.length = 0; lookup.answer = null; });

test('an email whose domain cannot get mail is refused with a kind note and never saved', async () => {
  for (const domain of ['gmail.con', 'yaho.com', 'gmail.co', 'alias.co']) {
    const { res, saved } = await join({ email: `pat@${domain}` });
    assert.equal(res.status, 400, domain);
    assert.equal((await res.json()).error, NO_MAIL, domain);
    assert.deepEqual(saved, [], domain);
  }
});

test('an email whose domain gets mail still joins', async () => {
  const { res, saved } = await join({ email: 'PatSmith@Gmail.com' });
  assert.equal(res.status, 200);
  assert.deepEqual(saved, ['patsmith@gmail.com']);
});

test('a lookup that is down, slow or talking nonsense saves nothing and asks the person to try again, since only checked emails are saved', async () => {
  const broken = {
    down: async () => { throw new TypeError('network'); },
    slow: async () => { throw new DOMException('late', 'TimeoutError'); },
    'server error': async () => new Response('oops', { status: 503 }),
    'not json': async () => new Response('<html>'),
    'json null': async () => Response.json(null),
    'no status': async () => Response.json({}),
    'lookup refused': async () => Response.json({ Status: 5 }),
  };
  for (const [name, answer] of Object.entries(broken)) {
    lookup.answer = answer;
    const { res, saved } = await join({ email: 'patsmith@gmail.com' });
    assert.equal(res.status, 503, name);
    assert.match((await res.json()).error, /couldn't check that email just now/, name);
    assert.deepEqual(saved, [], name);
  }
});

test('the lookup gets only the part after the @, and it has a time limit', async () => {
  await join({ email: 'secret.name@gmail.com' });
  assert.equal(lookup.asked.length, 1);
  const [{ url, init }] = lookup.asked;
  assert.equal(url.origin, 'https://cloudflare-dns.com');
  assert.equal(url.searchParams.get('name'), 'gmail.com');
  assert.equal(url.searchParams.get('type'), 'MX');
  assert.equal(init.headers.accept, 'application/dns-json');
  assert.doesNotMatch(url.href + JSON.stringify(init.headers), /secret/);
  assert.ok(init.signal instanceof AbortSignal);
});

test('a badly shaped email and a bot in the trap never cause a lookup', async () => {
  await join({ email: 'nope' });
  await join({ email: 'bot@gmail.con', website: 'http://spam' });
  assert.equal(lookup.asked.length, 0);
});

test('without the page script, a dead domain goes back to the page, which says why and marks the field', async () => {
  const { res, saved } = await join({ email: 'pat@gmail.con' }, true);
  assert.equal(res.status, 303);
  assert.equal(res.headers.get('location'), '/?error=domain#error');
  assert.deepEqual(saved, []);
  const attrs = {};
  const email = node({ setAttribute(k, v) { attrs[k] = v; } });
  const note = node({ textContent: '' });
  const page = node({ email, querySelector: (sel) => (sel === '.form-note' ? note : node()) });
  boot({ search: '?error=domain', lists: { '.waitlist': [page] } });
  assert.equal(note.textContent, NO_MAIL);
  assert.equal(note.dataset.state, 'error');
  assert.equal(attrs['aria-invalid'], 'true');
});

test('the privacy page says the part after the @ is looked up', () => {
  const text = shipped('privacy.html').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ');
  assert.match(text, /looks up the part after the @/);
  assert.match(text, /never the whole email/);
});
