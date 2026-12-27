const DAY = 86_400_000;

const bytes = (text) => new TextEncoder().encode(text);
const pack = (text) => btoa(text).replaceAll('+', '-').replaceAll('/', '_').replaceAll('=', '');
const unpack = (text) => atob(text.replaceAll('-', '+').replaceAll('_', '/'));
const oops = (name) => Object.assign(new Error(name), { name });

const signingKey = (secret) => {
  if (!secret) throw oops('no resend key');
  return crypto.subtle.importKey('raw', bytes(secret), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign', 'verify']);
};

export const makeToken = async (email, secret) => {
  const payload = pack(JSON.stringify({ email, at: Date.now() }));
  const signature = await crypto.subtle.sign('HMAC', await signingKey(secret), bytes(`confirm:${payload}`));
  return `${payload}.${pack(String.fromCharCode(...new Uint8Array(signature)))}`;
};

export const readToken = async (token, secret) => {
  const key = await signingKey(secret);
  try {
    const [payload, signature] = token.split('.');
    const ours = await crypto.subtle.verify('HMAC', key, Uint8Array.from(unpack(signature), (c) => c.charCodeAt(0)), bytes(`confirm:${payload}`));
    if (!ours) return null;
    const asked = JSON.parse(unpack(payload));
    return Date.now() - asked.at < DAY ? asked : null;
  } catch {
    return null;
  }
};

const hex = (buffer) => Array.from(new Uint8Array(buffer), (byte) => byte.toString(16).padStart(2, '0')).join('');

export const markerFor = async (inbox) => `sent:${hex(await crypto.subtle.digest('SHA-256', bytes(inbox)))}`;

export const spotFor = async (ip, secret) => {
  const home = ip.includes(':') ? ip.replace(/[^:]*$/, (last) => last.padStart(4, '0').slice(0, 2)) : ip;
  const today = new Date().toISOString().slice(0, 10);
  return `sent:from:${hex(await crypto.subtle.sign('HMAC', await signingKey(secret), bytes(`from:${today}:${home}`)))}`;
};

const HELLO = 'Hi! Someone typed this email into the HeyBelfy waitlist. If it was you, tap below and say yes. Belfy is still being built.';
const BYE = 'Not you? Ignore this.';

export const sendLink = async (email, token, secret) => {
  const link = `https://heybelfy.com/confirm.html#${token}`;
  const res = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: { authorization: `Bearer ${secret}`, 'content-type': 'application/json', 'user-agent': 'heybelfy-waitlist/1.0' },
    body: JSON.stringify({
      from: 'Belfy <hello@heybelfy.com>',
      to: email,
      subject: 'Is this your email?',
      text: `${HELLO}\n\nconfirm my email:\n${link}\n\n${BYE}`,
      html: `<p>${HELLO}</p><p><a href="${link}">confirm my email</a></p><p>${BYE}</p>`,
    }),
    signal: AbortSignal.timeout(8000),
  });
  if (res.ok) return;
  const { name } = await res.json().catch(() => ({}));
  throw oops(`resend ${res.status} ${name}`);
};
