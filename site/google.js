import { makeToken, readToken } from './email-link.js';

const BACK = 'https://heybelfy.com/api/google/back';
const FROM = ['https://accounts.google.com', 'accounts.google.com'];

export const askGoogle = async ({ GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET }) => {
  if (!GOOGLE_CLIENT_ID) throw new Error('no google id');
  const state = await makeToken('google', GOOGLE_CLIENT_SECRET);
  return `https://accounts.google.com/o/oauth2/v2/auth?${new URLSearchParams({ client_id: GOOGLE_CLIENT_ID, redirect_uri: BACK, response_type: 'code', scope: 'openid email', prompt: 'select_account', state, nonce: state })}`;
};

const readClaims = (token) => JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(token.split('.')[1].replaceAll('-', '+').replaceAll('_', '/')), (c) => c.charCodeAt(0))));

export const googleSays = async (answer, { GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET }) => {
  if (!GOOGLE_CLIENT_ID) throw new Error('no google id');
  const code = answer.get('code');
  const state = answer.get('state');
  const asked = await readToken(state, GOOGLE_CLIENT_SECRET);
  if (!code || !asked) return null;
  const res = await fetch('https://oauth2.googleapis.com/token', {
    method: 'POST',
    body: new URLSearchParams({ client_id: GOOGLE_CLIENT_ID, client_secret: GOOGLE_CLIENT_SECRET, code, grant_type: 'authorization_code', redirect_uri: BACK }),
    signal: AbortSignal.timeout(8000),
  });
  if (!res.ok) return null;
  const { iss, aud, exp, nonce, hd, email, email_verified: proven } = readClaims((await res.json()).id_token);
  const real = FROM.includes(iss) && aud === GOOGLE_CLIENT_ID && nonce === state && exp * 1000 > Date.now() && proven === true;
  return real && email ? { email, at: asked.at, sure: Boolean(hd) || /@gmail\.com$/i.test(email) } : null;
};
