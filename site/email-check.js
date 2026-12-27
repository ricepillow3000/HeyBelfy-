const SHAPE = /^(?=.{1,64}@)(?=[^@]*[a-z0-9])[a-z0-9_%+'&=!~\/-]+(\.[a-z0-9_%+'&=!~\/-]+)*@([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+([a-z]{2,63}|xn--[a-z0-9-]{1,58}[a-z0-9])$/;
const GMAIL = ['gmail.com', 'googlemail.com'];
const GMAIL_NAME = /^[a-z0-9]{6,30}$/;
const NOBODY = ['noreply', 'no-reply', 'no.reply', 'no_reply', 'donotreply', 'do-not-reply', 'postmaster', 'mailer-daemon', 'abuse'];
const TYPOS = {
  'gmail.com': ['gmial.com', 'gmai.com', 'gamil.com', 'gnail.com', 'gmil.com', 'ggmail.com', 'gemail.com', 'gimail.com', 'gmaol.com', 'gmsil.com'],
  'hotmail.com': ['hotmial.com', 'hotmai.com', 'hotmil.com', 'htmail.com'],
  'outlook.com': ['outloo.com', 'outlook.co', 'outllok.com', 'oulook.com', 'outloook.com', 'outlook.cm'],
  'icloud.com': ['iclod.com', 'icloud.co', 'icloud.cm', 'iclould.com', 'icluod.com', 'iclud.com'],
};
const THROWAWAY = [
  'mailinator.com', 'guerrillamail.com', 'guerrillamailblock.com', 'sharklasers.com', 'grr.la', 'spam4.me', 'yopmail.com', 'yopmail.fr',
  'temp-mail.org', 'tempmail.com', 'throwawaymail.com', 'trashmail.com', 'getnada.com', 'maildrop.cc', 'dispostable.com', 'mailnesia.com',
  'tempr.email', 'discard.email', 'emailondeck.com', 'mintemail.com', 'mail.tm', 'guerrillamail.info', 'guerrillamail.net', 'guerrillamail.org',
  'guerrillamail.biz', 'guerrillamail.de', 'pokemail.net', 'trashmail.de', 'mailinator.net', 'binkmail.com', '1secmail.com', 'getairmail.com',
  'emailfake.com', 'mailcatch.com', 'temp-mail.io', 'tempmailo.com', 'minuteinbox.com', 'inboxkitten.com',
];
const RUDE = /fu+c+k|(?<!ba|rab|(?<![a-z])(?:[dhlnrz][aou]|or))bitch(?!am|en|ell|um|at|ute)|(?<!ko|koe|ho|hoe|hen)nigg(?:er|a(?!ndre))|faggot(?!ter)|a(?:ss|rse)hole|(?:bull|dip|holy|eat)shit(?!a)|cocksuck|shit(?:head|face|bag|hole)|(?:of|big)shit(?!a)|(?:dick|cunt|ass)face|(?:dumb|jack|fat|my)ass(?![a-z])|suckmy|blowjob|cumshot|porn(?:hub|star)|sexy(?:girl|boy)|big(?:dick|cock|boobs|tits)(?![a-z])|dickhead|whore|(?<!w)hitler|(?<![a-z])(?:shit|shitty|cunt|slut|slutty|twat|wanker|penis|vagina|pussy|porn|porno|dildo|tits|boobs|sex|sexy|rape|rapist|retard|retarded)s?(?![a-z])/;
const LOOKS_LIKE = { 0: 'o', 1: 'i', 3: 'e', 4: 'a', 5: 's', 7: 't' };
const BAD = { error: "Hmm, that email doesn't look quite right. Is the @ or the dot missing?", code: 'email' };
const OTHER = { error: "Hmm, we can't use that one. Got another email you check?", code: 'other' };

const throwaway = (host) => THROWAWAY.some((name) => `.${host}`.endsWith(`.${name}`));

const rude = (email) => {
  const words = email.replace(/(?<![a-z0-9])([a-z0-9])[._-](?=[a-z0-9](?![a-z0-9]))/g, '$1');
  return RUDE.test(words) || RUDE.test(words.replace(/[013457](?=[a-z0-9]*[a-z])/g, (digit) => LOOKS_LIKE[digit]));
};

export const checkEmail = (typed, mailServers = []) => {
  const email = (typeof typed === 'string' ? typed : '').trim().toLowerCase();
  if (email.length > 254 || !SHAPE.test(email)) return BAD;
  const [name, domain] = email.split('@');
  const meant = Object.keys(TYPOS).find((host) => TYPOS[host].includes(domain));
  if (meant) return { error: `Hmm, did you mean ${meant}?`, code: 'domain' };
  const gmail = GMAIL.includes(domain);
  const [untagged] = name.split('+');
  const inbox = gmail ? untagged.replaceAll('.', '') : untagged;
  if (rude(email) || NOBODY.includes(inbox) || (gmail && !GMAIL_NAME.test(inbox)) || [domain, ...mailServers].some(throwaway)) return OTHER;
  const whole = `${inbox}@${gmail ? 'gmail.com' : domain}`;
  return { email, key: gmail ? whole : email, inbox: whole };
};
