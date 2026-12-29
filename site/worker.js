import { checkEmail } from './email-check.js';
import { askGoogle, googleSays } from './google.js';
import { makeToken, markerFor, readToken, sendLink, spotFor } from './email-link.js';

const MAX_BODY = 4096;
const DAILY_EMAILS = 10;

const json = (body, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json', 'cache-control': 'no-store' },
  });

const person = (ip) => {
  if (!ip.includes(':') || ip.includes('.')) return ip;
  const [head, tail = ''] = ip.toLowerCase().split('::');
  const h = head ? head.split(':') : [];
  const t = tail ? tail.split(':') : [];
  return [...h, ...Array(8 - h.length - t.length).fill('0'), ...t].slice(0, 4).map((g) => g.replace(/^0+(?=.)/, '')).join(':');
};

const SAFE = { 'x-content-type-options': 'nosniff', 'content-security-policy': "frame-ancestors 'none'" };

const capped = async (request, type) => {
  const parts = [];
  let size = 0;
  for await (const chunk of request.body ?? []) {
    size += chunk.length;
    if (size > MAX_BODY) return null;
    parts.push(chunk);
  }
  return new Response(new Blob(parts), { headers: { 'content-type': type } });
};

const askMailServers = async (domain) => {
  try {
    const res = await fetch(`https://cloudflare-dns.com/dns-query?name=${domain}&type=MX`, {
      headers: { accept: 'application/dns-json' },
      signal: AbortSignal.timeout(3000),
    });
    const { Status, Answer = [] } = await res.json();
    if (!res.ok || ![0, 3].includes(Status)) return null;
    return Answer.filter(({ type }) => type === 15).flatMap(({ data }) => data.toLowerCase().match(/[^\s.]+(\.[^\s.]+)*\.[a-z][^\s.]*/)?.[0] ?? []);
  } catch {
    return null;
  }
};

const findMailServers = async (domain) => (await askMailServers(domain)) ?? askMailServers(domain);

const redirect = (to) => new Response(null, { status: 303, headers: { location: to } });

const STUCK = { error: "Hmm, something's stuck on our side. Give it a minute and try again?", code: 'stuck' };
const SOON = { error: "Hmm, we just tried that one. Give it a minute and try again?", code: 'soon' };
const BUSY = { error: "Whoa, that's a lot of tries in a row. Your email didn't save, so give it a minute and try again.", code: 'busy' };
const CROWD = { error: "That's a lot of emails from one spot today. Try again tomorrow?", code: 'crowd' };
const GOOGLE = { error: "Hmm, Google didn't say yes. Want to type your email instead?", code: 'google' };
const QUOTA = { error: "We're all out of emails today. Try again another day?", code: 'quota' };

const UNSURE = { error: "Hmm, we couldn't check that email just now. Give it a minute and try again?", code: 'check', status: 503 };
const DEAD = { error: "Hmm, the part after the @ can't get mail. Is it spelled right?", code: 'domain' };

const complain = ({ name }) => console.error('waitlist', name);

const readEntry = (text) => {
  try {
    return JSON.parse(text);
  } catch (error) {
    complain(error);
    return null;
  }
};

const vet = async (typed) => {
  const read = checkEmail(typed);
  if (read.error) return read;
  const servers = await findMailServers(read.email.split('@')[1]);
  if (!servers) return UNSURE;
  return servers.length ? checkEmail(read.email, servers) : DEAD;
};

const join = async ({ body, env, form, ip, refuse }) => {
  const ok = () => (form ? redirect('/?sent=1#sent') : json({ message: 'Check your inbox!' }));
  if (body.website) return ok();

  const { email, inbox, ...no } = await vet(body.email);
  if (no.error) return refuse(no, no.status);

  const token = await makeToken(email, env.RESEND_API_KEY);
  const marker = await markerFor(inbox);
  if (await env.WAITLIST.get(marker)) return ok();
  const spot = await spotFor(ip, env.RESEND_API_KEY);
  const sent = Number(await env.WAITLIST.get(spot));
  if (sent >= DAILY_EMAILS) return refuse(CROWD, 429);
  if (env.SPOT_LIMITER && !(await env.SPOT_LIMITER.limit({ key: spot })).success) return refuse(BUSY, 429);
  if (env.EMAIL_LIMITER && !(await env.EMAIL_LIMITER.limit({ key: marker })).success) return refuse(SOON, 429);
  await sendLink(email, token, env.RESEND_API_KEY);
  await Promise.all([[marker, '1'], [spot, `${sent + 1}`]].map(([name, value]) => env.WAITLIST.put(name, value, { expirationTtl: 86400 }).catch(complain)));
  return ok();
};

const save = async (asked, env) => {
  const { email, key } = checkEmail(asked?.email);
  if (!key) return false;

  const spots = [key, email];
  const saved = await Promise.all(spots.map((spot) => env.WAITLIST.get(spot)));
  const at = Math.max(saved.findIndex(Boolean), 0);
  const entry = { email, createdAt: new Date(asked.at).toISOString(), ...readEntry(saved[at]) };
  if (!entry.confirmedAt) await env.WAITLIST.put(spots[at], JSON.stringify({ ...entry, confirmedAt: new Date().toISOString() }));
  return true;
};

const confirm = async ({ body, env }) => ((await save(await readToken(body.token, env.RESEND_API_KEY), env))
  ? json({ message: "You're on the list!" })
  : json({ error: "This link ran out or doesn't look right. Pop your email in again?" }, 400));

const finishGoogle = async (tools) => {
  const { env, refuse, url } = tools;
  const asked = await googleSays(url.searchParams, env);
  if (!asked) return refuse(GOOGLE);
  if (!asked.sure) return join({ ...tools, body: { email: asked.email }, form: true });
  const no = await vet(asked.email);
  if (no.error) return refuse(no, no.status);
  await save(asked, env);
  return redirect('/?joined=1#joined');
};

const startGoogle = async ({ env }) => redirect(await askGoogle(env));
const visits = { '/api/google': startGoogle, '/api/google/back': finishGoogle };
const actions = { '/api/waitlist': join, '/api/confirm': confirm };

const attempt = async (run, refuse) => {
  try {
    return await run();
  } catch (error) {
    complain(error);
    return refuse(/quota_exceeded$/.test(error.name) ? QUOTA : STUCK, 503);
  }
};

const routes = {
  async fetch(request, env) {
    const url = new URL(request.url);
    const visit = visits[url.pathname];
    const action = visit ?? actions[url.pathname];
    if (!action) return new Response('Not found', { status: 404 });
    const allow = visit ? 'GET' : 'POST';
    if (request.method !== allow) return new Response('Method not allowed', { status: 405, headers: { allow } });
    if (!visit && request.headers.get('sec-fetch-site') === 'cross-site') {
      return json({ error: 'Cross-site posts are not allowed.' }, 403);
    }
    if (visit && (request.headers.get('sec-fetch-dest') ?? 'document') !== 'document') {
      return json({ error: 'This only opens as its own page.' }, 403);
    }
    const type = request.headers.get('content-type') || '';
    const form = Boolean(visit) || /^(application\/x-www-form-urlencoded|multipart\/form-data)/i.test(type);
    const refuse = ({ error, code }, status = 400) => (form ? redirect(`/?error=${code}#error`) : json({ error }, status));
    const ip = person(request.headers.get('cf-connecting-ip') ?? '');
    if (visit !== startGoogle && env.SIGNUP_LIMITER && !(await env.SIGNUP_LIMITER.limit({ key: ip })).success) {
      return refuse(BUSY, 429);
    }
    if (visit) return attempt(() => visit({ env, ip, refuse, url }), refuse);
    if (Number(request.headers.get('content-length')) > MAX_BODY) {
      return json({ error: 'That request is too big.' }, 413);
    }

    if (!form && !/^application\/json/i.test(type)) {
      return json({ error: 'Please send JSON or a form.' }, 415);
    }

    let body;
    try {
      const read = await capped(request, type);
      if (!read) return json({ error: 'That request is too big.' }, 413);
      body = form ? Object.fromEntries(await read.formData()) : await read.json();
    } catch {
      return json({ error: 'Please send an email.' }, 400);
    }
    if (!body || typeof body !== 'object') return json({ error: 'Please send an email.' }, 400);

    return attempt(() => action({ body, env, form, ip, refuse }), refuse);
  },
};

export default {
  async fetch(request, env) {
    const res = await routes.fetch(request, env);
    for (const [name, value] of Object.entries(SAFE)) res.headers.set(name, value);
    return res;
  },
};
