export const lookup = { asked: [], answer: null };
export const mail = { sent: [], answer: null };
export const RESEND_API_KEY = 're_practice';
export const lastToken = () => mail.sent.at(-1).body.text.match(/https:\/\/heybelfy\.com\/confirm\.html#(\S+)/)[1];

export const sayingYes = (worker) => ({
  async fetch(request, env) {
    const { get, put } = env.WAITLIST ?? {};
    const people = get && { get: async (k) => (k.startsWith('sent:') ? null : get(k)), put: async (k, v) => (k.startsWith('sent:') ? undefined : put(k, v)) };
    mail.sent.length = 0;
    const res = await worker.fetch(request, { RESEND_API_KEY, ...env, WAITLIST: people });
    if (!mail.sent.length) return res;
    const body = JSON.stringify({ token: lastToken() });
    const yes = await worker.fetch(new Request('https://heybelfy.test/api/confirm', { method: 'POST', headers: { 'content-type': 'application/json' }, body }), { RESEND_API_KEY, WAITLIST: people });
    if (!yes.ok) throw new Error(`the yes was refused: ${yes.status}`);
    return res;
  },
});

const mx = (data) => ({ Status: 0, Answer: [{ type: 15, data }] });
const REAL = {
  'gmail.con': { Status: 3 },
  'yaho.com': { Status: 0 },
  'gmail.co': mx('0 .'),
  'alias.co': { Status: 0, Answer: [{ type: 5, data: 'elsewhere.co.' }] },
};

globalThis.fetch = async (url, init) => {
  const asked = new URL(url);
  if (asked.hostname === 'api.resend.com') {
    mail.sent.push({ url: asked.href, init, body: JSON.parse(init.body) });
    return mail.answer ? mail.answer() : Response.json({ id: 'practice' });
  }
  lookup.asked.push({ url: asked, init });
  if (lookup.answer) return lookup.answer(asked, init);
  return Response.json(REAL[asked.searchParams.get('name')] ?? mx('10 mail.b.co.'));
};
