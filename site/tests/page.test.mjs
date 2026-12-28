import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');
const html = read('index.html');
const css = read('style.css');
const text = html.replace(/<script[\s\S]*?<\/script>/g, '').replace(/<style[\s\S]*?<\/style>/g, '').replace(/<[^>]+>/g, ' ');

test('John 2026-12-27: says clearly in the footer that Belfy is a prototype that cannot float yet, and "we are building her in public" lives in John\'s note, his own words', () => {
  const stage = html.match(/<div class="stage">[\s\S]*?<div class="capsule">/)?.[0] ?? '';
  assert.doesNotMatch(stage, /Concept|in public/i, 'nothing but her mood sits by the picture');
  const note = html.match(/<section class="note"[\s\S]*?<\/section>/)?.[0] ?? '';
  assert.match(note, /<span class="caption">we(’|')re building her in public<\/span>/, 'John\'s words, under his picture');
  assert.match(html.match(/<footer[\s\S]*?<\/footer>/)[0], /<p>Belfy is a prototype and can't float yet\.<\/p>/);
  assert.match(text, /We're building her\. We'll email when she can float\./, 'the first screen says it too');
  assert.match(text, /belfy can&#39;t do this yet\./, 'and so does the fix');
});

test('no price tag, no dollar sign, no ship date, no fake counts or reviews; John 2026-12-23: the ask says joining is free and there is no price yet, once, so nobody feels tricked (his shorter words, 2026-12-27)', () => {
  const honest = /joining is free\. no price yet\./g;
  assert.equal((text.match(honest) ?? []).length, 1, 'the one honest line about price');
  assert.match(text, /Belfy is a prototype and can't float yet\./);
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

test('John 2026-12-27: has the slogan, the welcome sentence, the alarm story and the cheering line in his letter', () => {
  assert.match(html, /<h1 id="hero-title">a floating robot seal that keeps you company<\/h1>/);
  assert.match(html, /<p class="lede"><strong class="why">On bad days, your friends can still reach you\.<\/strong> <span class="row"><img src="img\/belfy-crayon\.webp"[^>]*alt=""[^>]*>Belfy will float around your home to cheer you up\.<\/span> <span class="row"><img src="img\/phone\.webp"[^>]*alt=""[^>]*>Friends send Belfy a fish from their phone to say hi\. She'll float to you\. Say hi back\.<\/span>/, 'John 2026-12-27, "i like the older design": two short lines, a little picture each');
  assert.match(html, /she\'d hide and hum to wake you up/);
  assert.match(html, /she&#39;ll cheer you on even when no one&#39;s watching\./);
});

test('copy stays in future/concept tense', () => {
  assert.ok(!/who wakes you up|Belfy calls you|she makes|she floats|she plays|won(’|')t stop/i.test(text));
});

test('the privacy line sits in the form, right under the join button, and the page it opens says what happens to your email and how to leave', () => {
  const form = html.slice(html.indexOf('<form'), html.indexOf('</form>'));
  assert.ok(form.length > 0);
  const line = form.match(/<p class="privacy">([\s\S]*?)<\/p>/)[1];
  assert.equal(line.replace(/<[^>]+>/g, '').replace(/&#39;/g, "'"), "by joining, you're 13+ and agree to our terms and privacy.");
  assert.ok(form.indexOf(line) > form.indexOf('type="submit"'));
  const linked = read(line.match(/href="([^"]+)">privacy</)[1]).replace(/<[^>]+>/g, '');
  assert.match(linked, /we email you a link first/);
  assert.match(linked, /To leave the list, email hello@heybelfy\.com/);
});

test('every section shows up once (no doubled windows after a merge)', () => {
  const ids = [...html.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]);
  const twice = ids.filter((id, i) => ids.indexOf(id) !== i);
  assert.deepEqual(twice, [], 'an id appears twice, so a window got copied in twice: keep one');
});
