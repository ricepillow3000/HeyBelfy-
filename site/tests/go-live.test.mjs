import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');

test('the page is served from site/ as worker assets', () => {
  assert.match(read('wrangler.toml'), /\[assets\]\r?\ndirectory = "\.\/"/);
});

test('heybelfy.com is a custom domain, with www too', () => {
  const toml = read('wrangler.toml');
  assert.match(toml, /pattern = "heybelfy\.com", custom_domain = true/);
  assert.match(toml, /pattern = "www\.heybelfy\.com", custom_domain = true/);
});

test('the sign-up limiter is 5 posts per 60 seconds', () => {
  const toml = read('wrangler.toml');
  assert.match(toml, /\[\[ratelimits\]\]\r?\nname = "SIGNUP_LIMITER"/);
  assert.match(toml, /limit = 5, period = 60/);
});

test('the WAITLIST save box id did not change', () => {
  assert.match(read('wrangler.toml'), /id = "bcbf1565f675434886b14ad0e93958e5"/);
});

test('private files are kept out of the served assets', () => {
  const lines = read('.assetsignore').split(/\r?\n/);
  for (const f of ['worker.js', 'email-check.js', 'email-link.js', 'google.js', 'wrangler.toml', 'tests', '.assetsignore', '*.md', '.*', 'node_modules', 'package.json', 'package-lock.json']) {
    assert.ok(lines.includes(f), `${f} must be in .assetsignore`);
  }
});

test('the page has a favicon and social preview tags pointing at real files', () => {
  const html = read('index.html');
  for (const p of ['og:title', 'og:description', 'og:image']) {
    assert.match(html, new RegExp(`<meta property="${p}" content="[^"]+"`), p);
  }
  const files = [html.match(/<link rel="icon"[^>]*href="([^"]+)"/)?.[1], html.match(/og:image" content="https:\/\/heybelfy\.com\/([^"]+)"/)?.[1]];
  for (const f of files) assert.ok(f && existsSync(new URL(`../${f}`, import.meta.url)), `${f} must exist in site/`);
});

test('a shared link shows a big 1200x630 card, not a small square photo', async () => {
  const html = read('index.html');
  const { decodePng } = await import('./png.mjs');
  assert.match(html, /<meta name="twitter:card" content="summary_large_image">/);
  assert.match(html, /<meta property="og:image:width" content="1200">/);
  assert.match(html, /<meta property="og:image:height" content="630">/);
  assert.match(html, /<meta property="og:image:alt" content="[^"]+">/);
  const file = new URL(`../${html.match(/og:image" content="https:\/\/heybelfy\.com\/([^"]+\.png)"/)?.[1]}`, import.meta.url);
  assert.ok(existsSync(file), 'og:image is a png in site/');
  const png = readFileSync(file);
  assert.ok(png.length < 150 * 1024, `${png.length} bytes is over 150 KB`);
  const { w, h } = decodePng(png);
  assert.deepEqual([w, h], [1200, 630]);
});
