import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');

test('the remove-me email is a real link on heybelfy.com', () => {
  const html = read('index.html');
  assert.match(html, /<a href="mailto:hello@heybelfy\.com">hello@heybelfy\.com<\/a>/, 'link the address so people can tap it');
  assert.doesNotMatch(html, /TODO: swap hello@heybelfy\.com/, 'we own heybelfy.com now; drop the placeholder note');
});

test('the worker is routed to heybelfy.com, not a placeholder', () => {
  const toml = read('wrangler.toml');
  assert.match(toml, /pattern = "heybelfy\.com\/api\/\*"/, 'route heybelfy.com/api/* to the worker');
  assert.match(toml, /zone_name = "heybelfy\.com"/);
  assert.doesNotMatch(toml, /heybelfy\.example/);
});
