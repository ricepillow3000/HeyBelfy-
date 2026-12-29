import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { html } from './source.mjs';

const hrefs = [...html.replace(/<feImage[^>]*>/g, '').matchAll(/\shref="([^"]*)"/g)].map((m) => m[1]);
const worker = readFileSync(new URL('../worker.js', import.meta.url), 'utf8');
const ids = new Set([...html.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]));

const broken = (href) => {
  if (/^(https:\/\/|mailto:)/.test(href)) return false;
  if (href.startsWith('/api/')) return !worker.includes(`'${href}'`);
  if (href.startsWith('#')) return !ids.has(href.slice(1));
  return !href || !existsSync(new URL(`../${href}`, import.meta.url));
};

test('every link in the page goes somewhere real: a section on the page, a file in the site folder, a web page or an email', () => {
  assert.ok(hrefs.length >= 15, `${hrefs.length} links found`);
  assert.deepEqual(hrefs.filter(broken), []);
});

test('every link that leaves the page is https or mailto, so nothing points at a plain http page', () => {
  assert.deepEqual(hrefs.filter((h) => /^http:/.test(h)), []);
});

test('the checks above can fail: a made up section, a missing file, an empty or bare hash link is caught', () => {
  for (const href of ['#way', 'licenses/OFL-vt.txt', '/api/nope', '', '#']) assert.ok(broken(href), `${JSON.stringify(href)} counts as broken`);
});

test('every link that leaves the page opens in a new tab with noopener and says so', () => {
  const links = html.match(/<a [^>]*href="https?:[^>]*>[\s\S]*?<\/a>/g);
  assert.ok(links.length >= 1);
  for (const a of links) {
    assert.match(a, /target="_blank"/, a);
    assert.match(a, /rel="noopener"/, a);
    assert.match(a, /opens in a new tab/, a);
  }
});
