import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { css, html, js } from './source.mjs';
import { declared, declaredAt } from './css.mjs';
import { faces, palette, resolve, ratio } from './colour.mjs';

const read = (f) => (existsSync(new URL(`../${f}`, import.meta.url)) ? readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n') : '');
const privacy = read('privacy.html');
const terms = read('terms.html');
const worker = read('worker.js') + read('email-link.js') + read('google.js');
const sound = read('sound.js');
const headers = read('_headers');
const wrangler = read('wrangler.toml');
const words = (page) => page.replace(/<[^>]+>/g, ' ').replace(/&#39;/g, "'").replace(/\s+/g, ' ');

const BRANDS = {
  'open.spotify.com': 'Spotify',
  'embed-cdn.spotifycdn.com': 'Spotify',
  'github.com': 'GitHub',
  'commons.wikimedia.org': 'Wikimedia Commons',
  'creativecommons.org': 'Creative Commons',
  'pmc.ncbi.nlm.nih.gov': 'PubMed Central',
  'www.census.gov': 'US Census',
  'zenodo.org': 'Zenodo',
};

test('the privacy and terms pages exist, are plain static pages, and need no script but the small one that reads the saved light or dark pick (John 2026-12-26)', () => {
  for (const [name, page] of [['privacy.html', privacy], ['terms.html', terms]]) {
    assert.match(page, /^<!doctype html>\n<html lang="en">/, name);
    assert.match(page, /<meta name="viewport" content="width=device-width, initial-scale=1">/, name);
    assert.match(page, /<link rel="stylesheet" href="style\.css">/, name);
    assert.match(page, /<h1[ >]/, name);
    assert.doesNotMatch(page.replace('<script src="pin.js"></script>', ''), /<script|<!--|\son[a-z]+=|<iframe|<form/i, `${name}: no other script, no comment, inline handler, frame or form`);
  }
});

test('both pages carry the site header and taskbar and a way back home', () => {
  for (const [name, page] of [['privacy.html', privacy], ['terms.html', terms]]) {
    assert.match(page, /<header class="nav">[\s\S]*<a class="wordmark" href="\/"/, `${name} header`);
    assert.match(page, /<nav class="taskbar" aria-label="Taskbar">\s*<a class="start" href="\/"><img src="img\/bar-start\.svg"[^>]* alt=""[^>]*>Home<\/a>\s*<i class="grip" aria-hidden="true"><\/i>(?:\s*<a class="quick"[^>]*><img [^>]*><\/a>){3}\s*<\/nav>/, `${name} taskbar`);
    assert.doesNotMatch(page, /#email|>join<|join-(?:round|square)|alt="join/, `${name} has a way home and no join button`);
    assert.match(page, /<div class="window[^"]*"[\s\S]*class="window-bar"/, `${name} window`);
    assert.match(page, /<a class="bevel button button-soft" href="\/">back home<\/a>/, `${name} back link`);
  }
  assert.match(privacy, /href="terms\.html"/);
  assert.match(terms, /href="privacy\.html"/);
});

test('the home page footer links to both pages with full-size taps', () => {
  const foot = html.slice(html.indexOf('<footer'), html.indexOf('</footer>'));
  for (const name of ['privacy', 'terms']) {
    const [, wide, high] = foot.match(new RegExp(`<a class="drawn" href="${name}\\.html"><img src="img/${name}\\.svg" width="(\\d+)" height="(\\d+)" alt="${name}"></a>`));
    for (const rem of [20, 23.4, 90]) {
      const { width, height } = declaredAt('.foot-links .drawn img', rem);
      assert.equal(width, 'auto');
      const tall = parseFloat(height) * 16;
      assert.ok(tall >= 44 && (tall * wide) / high >= 44, `${name} is ${(tall * wide) / high} by ${tall} at ${rem}rem`);
    }
  }
});

test('the line under the join form says what joining means, with both page names as links, and the form stays one box and one button', () => {
  const form = html.match(/<form class="waitlist"[\s\S]*?<\/form>/)[0];
  assert.match(form, /by joining, you&#39;re 13\+ and agree to our <a href="terms\.html">terms<\/a> and <a href="privacy\.html">privacy<\/a>\./);
  assert.ok(form.indexOf('by joining') > form.indexOf('id="note-hero"'), 'under the form note');
  assert.equal([...form.matchAll(/<input /g)].length, 2, 'the email box and the hidden trap only');
  assert.equal([...form.matchAll(/type="submit"/g)].length, 1);
});

test('John 2026-12-27: the home page says who makes her on the first screen, both pages say it too, and nobody calls HeyBelfy a company', () => {
  const hero = words(html.slice(html.indexOf('<section class="hero"'), html.indexOf('<section class="meet"')));
  assert.match(hero, /made by john &amp; mj, college students/);
  assert.doesNotMatch(words(html), /belong to HeyBelfy|HeyBelfy (?:owns|Inc|LLC)/);
  for (const page of [privacy, terms]) {
    assert.match(words(page), /made by two college students/);
    assert.doesNotMatch(words(page), /belong to HeyBelfy|HeyBelfy (?:owns|Inc|LLC)/);
  }
});

test('both pages say when they were last updated', () => {
  assert.match(privacy, /<time datetime="2026-12-27">December 27, 2026<\/time>/);
  assert.match(terms, /<time datetime="2026-12-27">December 27, 2026<\/time>/);
});

test('the privacy page tells the truth about what the worker saves: the email, when they asked and when they said yes, nothing else on the list, and a scrambled code for a day', () => {
  const names = (shape) => shape.split(',').map((k) => k.trim().split(':')[0]);
  const saved = [...names(worker.match(/const entry = \{([^}]*), \.\.\.readEntry\(saved\[at\]\) \}/)[1]), ...names(worker.match(/WAITLIST\.put\(spots\[at\], JSON\.stringify\(\{ \.\.\.entry,([^}]*)\}\)/)[1])];
  assert.deepEqual(saved, ['email', 'createdAt', 'confirmedAt'], 'the worker saves a new field: say so on the privacy page, then update this check');
  assert.match(worker, /WAITLIST\.put\(name, value, \{ expirationTtl: 86400 \}\)/, 'both codes go away after a day');
  assert.match(worker, /\[\[marker, '1'\], \[spot, `\$\{sent \+ 1\}`\]\]/, 'the codes hold nothing but a count');
  assert.equal([...worker.matchAll(/WAITLIST\.put\(/g)].length, 2);
  assert.deepEqual([...worker.matchAll(/\.put\(/g)].length, 2, 'any other put is a new thing we save');
  const calls = [...worker.matchAll(/env\.(\w+)\.(\w+)\(/g)].map((m) => `${m[1]}.${m[2]}`).sort();
  assert.deepEqual(calls, ['EMAIL_LIMITER.limit', 'SIGNUP_LIMITER.limit', 'SPOT_LIMITER.limit', 'WAITLIST.get', 'WAITLIST.get', 'WAITLIST.get', 'WAITLIST.put', 'WAITLIST.put'], 'a new env call: say what it does on the privacy page, then update this check');
  assert.doesNotMatch(worker, /\bmetadata\b/, 'KV metadata is a second place we save things');
  const text = words(privacy);
  assert.match(text, /your email/i);
  assert.match(text, /the date and time you joined/i);
  assert.match(text, /When you type your email to join, we email you a link first\. You're on the waitlist only after you open it and say yes\. Then we save your email, when you asked and when you said yes\./);
  assert.match(worker, /createdAt: new Date\(asked\.at\)\.toISOString\(\)/);
  assert.match(worker, /confirmedAt: new Date\(\)\.toISOString\(\)/);
  assert.doesNotMatch(text, /the day you joined/i, 'the worker saves the full time, so the page must not say day');
  assert.equal(worker.split('expirationTtl').length - 1, 1, 'the worker deletes one more thing on a timer: say how long on the privacy page');
  assert.match(text, /we keep a scrambled code of your inbox for a day/);
  assert.match(text, /We also keep a scrambled code of your internet connection for up to two days, to count how many emails it asked for\./);
  assert.match(text, /until you ask us to remove it/i);
  assert.match(worker, /cf-connecting-ip/);
  assert.match(text, /IP address/);
  assert.match(text, /rate limit|tries per minute/i);
  assert.match(text, /we don't save (?:IP addresses|it) on the list|IP address[^.]* (?:is|are) not saved/i);
});

test('both pages say a link comes first, who sends the email, and that a link you did not ask for can be ignored', () => {
  assert.deepEqual([...new Set([...worker.matchAll(/https:\/\/([\w.-]+)/g)].map((m) => m[1]))].sort(), ['accounts.google.com', 'api.resend.com', 'cloudflare-dns.com', 'heybelfy.com', 'oauth2.googleapis.com'], 'the worker talks to someone new: name them on the privacy page');
  assert.match(words(privacy), /Resend , a company in the United States, sends our emails\. It gets your email address and the message\./);
  assert.match(words(privacy), /Google only hears from this site if you press Continue with Google\. Then it knows you came from here, and it tells us your email\. We don't ask it for anything else, and we never see your password\./);
  for (const page of [privacy, terms]) {
    assert.match(words(page), /When you type your email to join, we email you a link first\. You're on the (?:waitlist|list) only after you (?:open it and )?say yes\./);
    assert.match(words(page), /If you press Continue with Google, Google tells us your email\. For Google's own emails and for work or school accounts we usually skip the link\./);
    assert.match(words(page), /every news email will have a way to unsubscribe/);
    assert.match(words(page), /Got a link you didn't ask for\? You can ignore it\./);
  }
});

test('every browser storage key the scripts use is listed on the privacy page, and the site sets no cookies', () => {
  const found = new Set();
  for (const text of [js, sound]) {
    for (const m of text.matchAll(/\b(?:localStorage|store)\.(?:getItem|setItem|removeItem)\(\s*(\w+|'[^']+')/g)) {
      const c = m[1].startsWith("'") ? [, m[1].slice(1, -1)] : text.match(new RegExp(`const ${m[1]} = '([^']+)'`));
      assert.ok(c, `cannot find the key behind ${m[1]}`);
      found.add(c[1]);
    }
  }
  assert.ok(found.size >= 2, [...found].join());
  for (const key of found) assert.ok(privacy.includes(`<code>${key}</code>`), `${key} is saved in the browser but the privacy page does not list it`);
  for (const text of [js, sound, worker, read('confirm.js')]) assert.doesNotMatch(text, /document\.cookie|sessionStorage|indexedDB|cookieStore|set-cookie/i, 'a new way to save things: list it on the privacy page, then update this check');
  assert.match(words(privacy), /We don't set any cookies/);
  assert.doesNotMatch(headers, /set-cookie/i, 'a header that sets cookies: list it on the privacy page');
  assert.match(words(privacy), /We clear it on your first visit after 30 days/);
  assert.doesNotMatch(words(privacy), /clears itself/);
  assert.match(js, /age <= 30 \* 86_400_000[^\n]*\n[^\n]*removeItem\(JOINED\)/, 'the 30 days is checked on a visit, not by a timer');
});

test('John 2026-12-23, the pitch links to a study and to the US Census: every outside place the page can reach is listed on the privacy page by name', () => {
  const csp = headers.match(/Content-Security-Policy: (.*)/)[1];
  const hosts = new Set([...csp.matchAll(/https:\/\/([\w.-]+)/g)].map((m) => m[1]));
  for (const m of html.matchAll(/href="https:\/\/([\w.-]+)/g)) hosts.add(m[1]);
  assert.ok(hosts.size >= 4, [...hosts].join());
  for (const host of hosts) {
    assert.ok(BRANDS[host], `${host} is new: add it to the privacy page and to BRANDS here`);
    assert.ok(words(privacy).includes(BRANDS[host]), `${BRANDS[host]} is missing from the privacy page`);
  }
  assert.match(wrangler, /\[\[kv_namespaces\]\]/);
  assert.match(wrangler, /\[\[ratelimits\]\]/);
  assert.doesNotMatch(wrangler, /^\s*\[+\s*(?:observability|logs)|\bobservability\b|\blogpush\b|\bhead_sampling_rate\b/im, 'logging keeps request details: say so on the privacy page, then update this check');
  const text = words(privacy);
  for (const part of ['Cloudflare', 'Workers', 'KV', 'Email Routing', 'inbox hosted by Google']) assert.ok(text.includes(part), part);
  assert.doesNotMatch(privacy + terms, /gmail|tucker/i, 'the private inbox address and name stay off the site');
});

test('pictures, the animation player and the stickers all load from our own site and the font is already on your device, so no page loads anything from another site', () => {
  for (const page of [html, privacy, terms]) assert.doesNotMatch(page, /<(?:script|link|img|source|iframe|video|audio)\b[^>]*\s(?:src|href)="(?:https?:)?\/\//i);
  assert.match(words(privacy), /The pictures and animations load from this site, and the font is already on your device/);
  assert.doesNotMatch(css, /@font-face|@import|url\(\s*["']?(?:https?:)?\/\//, 'a font or picture that has to download makes that line untrue');
});

test('the privacy page covers who we are, what, why, how long, who gets it, your rights, kids and changes, in plain words', () => {
  const text = words(privacy);
  for (const part of ['HeyBelfy, a personal project made by two college students', 'John runs the site and the waitlist', 'What we save', 'Why', 'How long', 'Who else sees it', 'Your choices', 'Kids', 'Changes', 'hello@heybelfy.com', 'we never sell', 'under 13', 'delete', 'see, fix or delete']) assert.ok(text.toLowerCase().includes(part.toLowerCase()), part);
  assert.match(text, /only email you about Belfy/);
  assert.match(text, /way to unsubscribe/);
  assert.match(text, /complain to your local privacy office/i);
});

test('the terms cover what the site is, age, rules, money, ownership, no promises, Georgia law, copyright, contact and changes', () => {
  const text = words(terms);
  for (const part of ['HeyBelfy, a personal project made by two college students', 'John runs the site and the waitlist', 'not a promise of a product, a price or a ship date', '13 or older', 'no spam sign-ups', 'bots', 'hateful', 'we can remove', 'nothing is for sale', 'free', 'before anyone pays', 'belong to the people who make HeyBelfy', 'as is', 'liable', 'Georgia', 'copyright', 'hello@heybelfy.com', 'change or end the waitlist', 'Changes']) assert.ok(text.toLowerCase().includes(part.toLowerCase()), part);
  assert.match(text, /way to unsubscribe/);
  assert.doesNotMatch(text, /\b\d{3,5} [A-Z][a-z]+ (?:Street|St|Road|Rd|Ave|Avenue|Drive|Dr)\b/, 'no street address on the site');
});

test('the pages never overclaim: no compliance seals, no big security words', () => {
  for (const page of [privacy, terms]) assert.doesNotMatch(words(page), /fully compliant|GDPR[- ]compliant|CCPA[- ]compliant|certified|bank-level|military|100% secure|unhackable|guarantee/i);
});

test('no long dashes and no italics on the new pages', () => {
  for (const page of [privacy, terms]) {
    assert.doesNotMatch(page, /[\u2014\u2013]/);
    assert.doesNotMatch(page, /<em[ >]|<cite|font-style/);
  }
});

test('the reading text and the links on the new pages hold 4.5 to 1 on the window faces', () => {
  const text = declared('body').color;
  const low = [];
  for (const mode of ['light', 'dark']) {
    const vars = palette(mode);
    for (const face of ['var(--white)', 'var(--icy)']) {
      for (const colour of [text, declared('a').color]) {
        const seen = ratio(resolve(colour, vars), resolve(face, vars));
        if (seen < 4.5) low.push(`${colour} on ${face} in ${mode} is ${seen.toFixed(2)}`);
      }
    }
  }
  assert.deepEqual(low, []);
});

test('John 2026-12-27, the navy to blue title bar: its white words hold 4.5 to 1 all the way to the three buttons on the smallest phone', () => {
  const bar = 280;
  const buttons = 54;
  for (const mode of ['light', 'dark']) {
    const vars = palette(mode);
    const [left, right] = faces(declared('.window-bar').background, vars);
    const end = left.map((c, i) => c + (right[i] - c) * ((bar - buttons) / bar));
    for (const colour of [left, end]) {
      const seen = ratio(resolve(declared('.window-name').color, vars), colour);
      assert.ok(seen >= 4.5, `${mode}: ${seen.toFixed(2)}`);
    }
  }
});
