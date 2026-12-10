import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');
const html = read('index.html');
const css = read('style.css');
const text = html.replace(/<script[\s\S]*?<\/script>/g, '').replace(/<style[\s\S]*?<\/style>/g, '').replace(/<[^>]+>/g, ' ');

test('says clearly Belfy is a concept, near the picture', () => {
  assert.match(html, /Concept:\s*we(’|')re building her in public/i);
  const svgAt = html.indexOf('<svg', html.indexOf('win-logo'));
  const labelAt = html.search(/Concept:\s*we(’|')re building her in public/i);
  assert.ok(svgAt > -1 && Math.abs(labelAt - svgAt) < 2500, 'label must sit next to the seal picture');
  assert.match(text, /not (built|real) yet|still being built|doesn(’|')t exist yet/i);
});

test('no price, no dollar sign, no ship date, no fake counts or reviews', () => {
  assert.ok(!/\$|€|£|\bUSD\b|\bpre-?order|\bprice\b/i.test(text), 'no price talk');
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
  assert.match(html, /<select[^>]*name="use"/);
  assert.match(html, /<label[^>]*for="use"/);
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
  assert.match(html, /An alarm clock you have to get out of bed to pet\./);
  assert.match(html, /Still using your phone as an alarm clock\? Oops, try again! :\)/);
  assert.match(html, /3 times|three times/i);
});

test('copy stays in future/concept tense', () => {
  assert.ok(!/who wakes you up|Belfy calls you|she makes|she floats|she plays|won(’|')t stop/i.test(text));
});

test('privacy line sits by the form', () => {
  const form = html.slice(html.indexOf('<form'), html.indexOf('</form>'));
  const around = html.slice(html.indexOf('<form') - 600, html.indexOf('</form>') + 600);
  assert.ok(form.length > 0);
  assert.match(around.replace(/<[^>]+>/g, ''), /We only save your email and your answer\. Want off the list\? Email hello@heybelfy\.com\./);
});

test('every section shows up once (no doubled windows after a merge)', () => {
  const ids = [...html.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]);
  const twice = ids.filter((id, i) => ids.indexOf(id) !== i);
  assert.deepEqual(twice, [], 'an id appears twice, so a window got copied in twice: keep one');
});
