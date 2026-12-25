export const lookup = { asked: [], answer: null };

const mx = (data) => ({ Status: 0, Answer: [{ type: 15, data }] });
const REAL = {
  'gmail.con': { Status: 3 },
  'yaho.com': { Status: 0 },
  'gmail.co': mx('0 .'),
  'alias.co': { Status: 0, Answer: [{ type: 5, data: 'elsewhere.co.' }] },
};

globalThis.fetch = async (url, init) => {
  const asked = new URL(url);
  lookup.asked.push({ url: asked, init });
  if (lookup.answer) return lookup.answer(asked, init);
  return Response.json(REAL[asked.searchParams.get('name')] ?? mx('10 mail.b.co.'));
};
