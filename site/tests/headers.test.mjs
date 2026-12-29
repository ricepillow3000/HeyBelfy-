import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, js } from './source.mjs';

const flows = readFileSync(new URL('./flows.e2e.mjs', import.meta.url), 'utf8');

const lines = readFileSync(new URL('../_headers', import.meta.url), 'utf8').replace(/\r\n/g, '\n').split('\n').filter(Boolean);
const rule = lines[0];
const sent = Object.fromEntries(lines.slice(1, lines.findIndex((l, i) => i && !l.startsWith(' '))).map((l) => { assert.match(l, /^ {2}[A-Za-z-]+: \S/, l); const [k, ...v] = l.trim().split(': '); return [k.toLowerCase(), v.join(': ')]; }));
const policy = Object.fromEntries(sent['content-security-policy'].split('; ').map((d) => { const [name, ...values] = d.split(' '); return [name, values]; }));

test('the first rule covers every path, and the cache rules for the font, the player and the pictures come after it', () => {
  assert.equal(rule, '/*');
  assert.deepEqual(lines.filter((l) => !l.startsWith(' ')), ['/*', '/fonts/*', '/vendor/*', '/gif/*', '/img/*']);
});

test('the safety headers are all there with their strict values', () => {
  assert.equal(sent['strict-transport-security'], 'max-age=31536000; includeSubDomains');
  assert.equal(sent['x-content-type-options'], 'nosniff');
  assert.equal(sent['referrer-policy'], 'strict-origin-when-cross-origin');
  assert.equal(sent['permissions-policy'], 'camera=(), microphone=(), geolocation=()');
  assert.doesNotMatch(sent['permissions-policy'], /autoplay|encrypted-media/, 'the song player needs both');
});

test('the content policy only lets the page load its own things, and nothing can frame it or move its base', () => {
  assert.deepEqual(policy['default-src'], ["'self'"]);
  assert.deepEqual(policy['script-src'], ["'self'", "'wasm-unsafe-eval'", "'unsafe-eval'", 'https://open.spotify.com', 'https://embed-cdn.spotifycdn.com']);
  assert.deepEqual(policy['frame-src'], ['https://open.spotify.com']);
  assert.deepEqual(policy['img-src'], ["'self'", 'data:', 'blob:']);
  assert.deepEqual(policy['font-src'], ["'self'"]);
  assert.deepEqual(policy['media-src'], ["'self'", 'blob:'], 'an update video is fetched whole and then played, since the host cannot send iPhones a video in parts');
  assert.deepEqual(policy['connect-src'], ["'self'"]);
  assert.deepEqual(policy['object-src'], ["'none'"]);
  assert.deepEqual(policy['base-uri'], ["'none'"]);
  assert.deepEqual(policy['form-action'], ["'self'"]);
  assert.deepEqual(policy['frame-ancestors'], ["'none'"]);
});

test('the whole content policy is pinned: Spotify gets the script and the frame for the profile song, and no other origin gets anything', () => {
  assert.equal(sent['content-security-policy'], "default-src 'self'; script-src 'self' 'wasm-unsafe-eval' 'unsafe-eval' https://open.spotify.com https://embed-cdn.spotifycdn.com; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; media-src 'self' blob:; connect-src 'self'; frame-src https://open.spotify.com; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'");
  assert.deepEqual(sent['content-security-policy'].match(/https?:\/\/[^\s;]+/g), ['https://open.spotify.com', 'https://embed-cdn.spotifycdn.com', 'https://open.spotify.com']);
});

test('inline styles are allowed only because the page really has some: style attributes, and no style block any more', () => {
  assert.deepEqual(policy['style-src'], ["'self'", "'unsafe-inline'"]);
  assert.equal(policy['style-src-attr'], undefined);
  assert.match(html, /\sstyle="/, 'if no style attribute is left, drop unsafe-inline');
  assert.doesNotMatch(html, /<style/);
  assert.doesNotMatch(js, /setAttribute\(\s*['"]style['"]|insertAdjacentHTML|innerHTML\s*=/);
});

test("eval is allowed only for John's Spotify song player (HB-86): script-src only, never inline script anywhere, and my own scripts never call eval", () => {
  assert.doesNotMatch(sent['content-security-policy'], /script-src[^;]*('unsafe-inline'|'strict-dynamic'|\*)/);
  assert.deepEqual(Object.keys(policy).filter((d) => /'unsafe-eval'/.test(policy[d].join(' '))), ['script-src']);
  assert.deepEqual(Object.keys(policy).filter((d) => d !== 'style-src' && policy[d].includes("'unsafe-inline'")), []);
  for (const [name, text] of [['app.js', js], ['pin.js', readFileSync(new URL('../pin.js', import.meta.url), 'utf8')], ['sound.js', readFileSync(new URL('../sound.js', import.meta.url), 'utf8')]]) {
    assert.doesNotMatch(text, /\beval\s*\(|\bnew\s+Function\b|\bFunction\s*\(|\bset(Timeout|Interval)\s*\(/, `${name} must not run strings as code: no eval, no new Function, and no timers at all, since a timer can run a string`);
  }
  assert.doesNotMatch(html, /<script(?![^>]*\ssrc=)[^>]*>/);
  assert.doesNotMatch(html, /\son[a-z]+="/);
});

test('the policy check in the e2e waits for every Rive piece before it reads violations', () => {
  const from = flows.indexOf('the content policy');
  const step = flows.slice(from, flows.indexOf('window.violations)', from));
  assert.ok(from > 0 && step.length > 0);
  for (const piece of ['.stick.rive-on', '.time-machine', '.rive-on']) assert.ok(step.includes(piece), piece);
});
