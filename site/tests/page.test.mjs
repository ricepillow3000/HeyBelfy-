import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');
const html = read('index.html');
const css = read('style.css');
const text = html.replace(/<script[\s\S]*?<\/script>/g, '').replace(/<style[\s\S]*?<\/style>/g, '').replace(/<[^>]+>/g, ' ');

test('says clearly Belfy is a concept in the footer, and "we are building her in public" lives in John\'s note, his own words', () => {
  const stage = html.match(/<div class="stage">[\s\S]*?<div class="capsule">/)?.[0] ?? '';
  assert.doesNotMatch(stage, /Concept|in public/i, 'nothing but her mood sits by the picture');
  const note = html.match(/<section class="note"[\s\S]*?<\/section>/)?.[0] ?? '';
  assert.match(note, /<span class="caption">we(’|')re building her in public<\/span>/, 'John\'s words, under his picture');
  assert.match(html.match(/<footer[\s\S]*?<\/footer>/)[0], /Belfy is a concept and doesn(’|')t exist yet/);
  assert.match(text, /not (built|real) yet|still being built|doesn(’|')t exist yet/i);
});

test('no price tag, no dollar sign, no ship date, no fake counts or reviews; John 2026-12-23: the ask says joining is free and there is no price yet, once, so nobody feels tricked', () => {
  const honest = /joining is free\. belfy is still a concept, so she has no price yet, and you&#39;ll see it before anyone pays\./g;
  assert.equal((text.match(honest) ?? []).length, 1, 'the one honest line about price');
  assert.match(text, /Belfy is a concept and doesn't exist yet\./);
  assert.ok(!/\$|€|£|\bUSD\b|\bpre-?order|\bprice\b/i.test(text.replace(honest, '')), 'no other price talk');
  assert.ok(!/\b(ships?|shipping|available|launch(es|ing)?)\s+(in|on|by)\b/i.test(text), 'no ship date');
  assert.ok(!/\b\d[\d,]*\s*\+?\s*(people|others|students|signups|sign-ups|users|on the (wait)?list)/i.test(text), 'no fake counts');
  assert.ok(!/testimonial|“[^”]{20,}”\s*[—-]/i.test(text), 'no testimonials');
});

test('signup form: posts to /api/waitlist with a labelled required email input', () => {
  const form = html.match(/<form[^>]*>/i)?.[0] ?? '';
  assert.match(form, /action="\/api\/waitlist"/);
  assert.match(form, /method="post"/i);
  const input = html.match(/<input[^>]*type="email"[^>]*>/i)?.[0] ?? '';
  assert.ok(input, 'email input exists');
  assert.match(input, /\brequired\b/);
  const id = input.match(/id="([^"]+)"/)?.[1];
  assert.ok(id && new RegExp(`<label[^>]*for="${id}"`).test(html), 'email input has a label');
  assert.doesNotMatch(html, /<select/, 'one field only: the email');
  assert.match(html, /name="website"/);
});

test('no external scripts, styles, fonts or CDNs', () => {
  assert.ok(!/<(script|link)[^>]+(src|href)="https?:\/\//i.test(html));
  assert.ok(!/@import|url\(\s*["']?https?:/i.test(css));
});

test('has lang, viewport, h1, and a live region for messages', () => {
  assert.match(html, /<html[^>]*lang="en"/);
  assert.match(html, /name="viewport"/);
  assert.equal((html.match(/<h1\b/g) || []).length, 1);
  assert.match(html, /aria-live="polite"/);
});

test('has both slogans and the three-tap alarm story', () => {
  assert.match(html, /she\'d hide and hum till you find her/);
  assert.match(html, /cheers you on/);
});

test('copy stays in future/concept tense', () => {
  assert.ok(!/who wakes you up|Belfy calls you|she makes|she floats|she plays|won(’|')t stop/i.test(text));
});

test('privacy line sits by the form', () => {
  const form = html.slice(html.indexOf('<form'), html.indexOf('</form>'));
  const around = html.slice(html.indexOf('<form') - 600, html.indexOf('</form>') + 600);
  assert.ok(form.length > 0);
  assert.match(around.replace(/<[^>]+>/g, ''), /If you type your email, first we email a link to check it(?:'|&#39;)s you\. After that, only her news\. To leave, email hello@heybelfy\.com\./);
});

test('every section shows up once (no doubled windows after a merge)', () => {
  const ids = [...html.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]);
  const twice = ids.filter((id, i) => ids.indexOf(id) !== i);
  assert.deepEqual(twice, [], 'an id appears twice, so a window got copied in twice: keep one');
});
