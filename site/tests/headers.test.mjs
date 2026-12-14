import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, js } from './source.mjs';

const flows = readFileSync(new URL('./flows.e2e.mjs', import.meta.url), 'utf8');

const lines = readFileSync(new URL('../_headers', import.meta.url), 'utf8').replace(/\r\n/g, '\n').split('\n').filter(Boolean);
const rule = lines[0];
const sent = Object.fromEntries(lines.slice(1).map((l) => { assert.match(l, /^ {2}[A-Za-z-]+: \S/, l); const [k, ...v] = l.trim().split(': '); return [k.toLowerCase(), v.join(': ')]; }));
const policy = Object.fromEntries(sent['content-security-policy'].split('; ').map((d) => { const [name, ...values] = d.split(' '); return [name, values]; }));

test('the headers file covers every path with one rule', () => {
  assert.equal(rule, '/*');
  assert.equal(lines.filter((l) => !l.startsWith(' ')).length, 1);
});

test('the safety headers are all there with their strict values', () => {
  assert.equal(sent['strict-transport-security'], 'max-age=31536000; includeSubDomains');
  assert.equal(sent['x-content-type-options'], 'nosniff');
  assert.equal(sent['referrer-policy'], 'strict-origin-when-cross-origin');
  assert.equal(sent['permissions-policy'], 'camera=(), microphone=(), geolocation=()');
});

test('the content policy only lets the page load its own things, and nothing can frame it or move its base', () => {
  assert.deepEqual(policy['default-src'], ["'self'"]);
  assert.deepEqual(policy['script-src'], ["'self'", "'wasm-unsafe-eval'"]);
  assert.deepEqual(policy['img-src'], ["'self'", 'data:', 'blob:']);
  assert.deepEqual(policy['font-src'], ["'self'"]);
  assert.deepEqual(policy['connect-src'], ["'self'"]);
  assert.deepEqual(policy['object-src'], ["'none'"]);
  assert.deepEqual(policy['base-uri'], ["'none'"]);
  assert.deepEqual(policy['form-action'], ["'self'"]);
  assert.deepEqual(policy['frame-ancestors'], ["'none'"]);
});

test('inline styles are allowed only because the page really has some: a style block in the hero svg and style attributes', () => {
  assert.deepEqual(policy['style-src'], ["'self'", "'unsafe-inline'"]);
  assert.equal(policy['style-src-attr'], undefined);
  assert.match(html, /<style>/, 'if no style block or attribute is left, drop unsafe-inline');
  assert.match(html, /\sstyle="/);
  assert.doesNotMatch(js, /setAttribute\(\s*['"]style['"]|insertAdjacentHTML|innerHTML\s*=/);
});

test('the policy never allows inline or eval script anywhere', () => {
  assert.doesNotMatch(sent['content-security-policy'], /script-src[^;]*'unsafe-(inline|eval)'/);
  assert.doesNotMatch(html, /<script(?![^>]*\ssrc=)[^>]*>/);
  assert.doesNotMatch(html, /\son[a-z]+="/);
});

test('the policy check in the e2e waits for every Rive piece before it reads violations', () => {
  const step = flows.slice(flows.indexOf('the content policy'));
  for (const on of ['.stick.rive-on', '.win-logo.rive-on', 'svg.px-seal.rive-on']) assert.ok(step.includes(on), on);
});
