import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';

const dir = new URL('./', import.meta.url);
const files = Object.fromEntries(readdirSync(dir).filter((f) => f.endsWith('.mjs')).map((f) => [f, readFileSync(new URL(f, dir), 'utf8')]));
const imported = (name, self) => Object.entries(files).some(([f, text]) => f !== self && [...text.matchAll(/\{([^{}]*)\}\s*(?:from|=\s*await import)/g)].some((m) => m[1].split(',').some((p) => p.trim().split(/\s+as\s+/)[0] === name)));

test('every helper in the tests is used, and every export is imported', () => {
  const found = [];
  for (const [file, text] of Object.entries(files)) {
    for (const [, exp, name] of text.matchAll(/^(export )?(?:const|let|function) (\w+)/gm)) {
      const uses = text.match(new RegExp(`\\b${name}\\b`, 'g')).length - 1;
      if (!uses && !(exp && imported(name, file))) found.push(`${file}: delete ${name}, nothing uses it`);
      else if (exp && !imported(name, file)) found.push(`${file}: drop the export on ${name}, no test file imports it`);
    }
  }
  assert.deepEqual(found, []);
});
