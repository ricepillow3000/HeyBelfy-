const USES = ['alarm', 'study buddy', 'routines', 'just a cute pet'];
const EMAIL_RE = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$/;
const MAX_BODY = 4096;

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

const redirect = (to) => new Response(null, { status: 303, headers: { location: to } });

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname !== '/api/waitlist') return new Response('Not found', { status: 404 });
    if (request.method !== 'POST') {
      return new Response('Method not allowed', { status: 405, headers: { allow: 'POST' } });
    }
    if (request.headers.get('sec-fetch-site') === 'cross-site') {
      return json({ error: 'Cross-site posts are not allowed.' }, 403);
    }
    if (env.SIGNUP_LIMITER && !(await env.SIGNUP_LIMITER.limit({ key: person(request.headers.get('cf-connecting-ip') ?? '') })).success) {
      return json({ error: 'Whoa, that is a lot of sign-ups. Please try again in a minute.' }, 429);
    }
    if (Number(request.headers.get('content-length')) > MAX_BODY) {
      return json({ error: 'That request is too big.' }, 413);
    }

    const type = request.headers.get('content-type') || '';
    const form = /^(application\/x-www-form-urlencoded|multipart\/form-data)/.test(type);
    if (!form && !type.startsWith('application/json')) {
      return json({ error: 'Please send JSON or a form.' }, 415);
    }

    let body;
    try {
      body = form ? Object.fromEntries(await request.formData()) : await request.json();
    } catch {
      return json({ error: 'Please send an email.' }, 400);
    }
    if (!body || typeof body !== 'object') return json({ error: 'Please send an email.' }, 400);

    const ok = () => (form ? redirect('/?joined=1') : json({ message: "You're on the list!" }));
    if (body.website) return ok();

    const email = String(body.email ?? '').trim().toLowerCase();
    if (email.length > 254 || email.includes('..') || !EMAIL_RE.test(email)) {
      return form ? redirect('/?error=email') : json({ error: 'That email does not look right. Can you check it?' }, 400);
    }

    if (!(await env.WAITLIST.get(email))) {
      const use = USES.includes(body.use) ? body.use : '';
      await env.WAITLIST.put(email, JSON.stringify({ email, use, createdAt: new Date().toISOString() }));
    }
    return ok();
  },
};
