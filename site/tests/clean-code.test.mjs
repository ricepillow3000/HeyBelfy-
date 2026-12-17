import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css, js, blocks } from './source.mjs';
import { declared, rulesIn } from './css.mjs';

const shipped = Object.fromEntries(['index.html', 'style.css', 'app.js', 'pin.js', 'sound.js', 'worker.js'].map((f) => [f, readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n')]));

test('no code comments anywhere in the shipped files: not in the page, the styles or the scripts', () => {
  assert.doesNotMatch(shipped['index.html'], /<!--/, 'html');
  assert.doesNotMatch(shipped['style.css'], /\/\*/, 'css');
  for (const f of ['app.js', 'pin.js', 'sound.js', 'worker.js']) assert.doesNotMatch(shipped[f], /(^|\s)\/\/|\/\*/m, f);
});

test('no comments in the shipped config either: not in wrangler.toml, the headers file or the asset ignore list', () => {
  for (const f of ['wrangler.toml', '_headers', '.assetsignore']) assert.doesNotMatch(readFileSync(new URL(`../${f}`, import.meta.url), 'utf8'), /(^|\s)#/m, f);
});

test('no em or en dashes in anything the shipped files say: page text, css content values, script strings', () => {
  for (const [f, text] of Object.entries(shipped)) assert.doesNotMatch(text, /[\u2014\u2013]/, `${f} has a long dash: use a comma, a colon or a new sentence`);
});

test('the visually hidden helper really hides: out of the flow, one pixel, clipped', () => {
  const sr = declared('.sr');
  assert.equal(sr.position, 'absolute');
  assert.equal(sr.width, '1px');
  assert.equal(sr.height, '1px');
  assert.equal(sr.overflow, 'hidden');
  assert.equal(sr['clip-path'], 'inset(50%)');
  assert.equal(sr['white-space'], 'nowrap');
});

test('every custom property the styles declare is used somewhere, so no spacing token sits unused', () => {
  const names = Object.keys(declared(':root')).filter((k) => k.startsWith('--'));
  assert.ok(names.length >= 15);
  const unused = names.filter((n) => !css.includes(`var(${n}`) && !js.includes(`'${n}'`) && !new RegExp(`var\\(--[\\w-]+\\)[^;}]*${n}`).test(css));
  assert.deepEqual(unused, [], 'delete these tokens');
});

test('a rule never repeats a value that its own plain selector already sets (no doubled mark rule)', () => {
  const rules = rulesIn();
  const doubled = [];
  for (const r of rules) {
    for (const sel of r.sels) {
      const parts = sel.split(/\s+/);
      if (parts.length < 2 || !/^[a-z][a-z0-9]*$/.test(parts.at(-1))) continue;
      for (const plain of rules.filter((p) => p.sels.includes(parts.at(-1)))) {
        for (const [k, v] of Object.entries(r.decls)) if (plain.decls[k] === v) doubled.push(`${sel}{${k}:${v}} repeats ${parts.at(-1)}`);
      }
    }
  }
  assert.deepEqual(doubled, []);
});

test('the leftovers of the old page are gone: the tab font, the disabled bevel, the unused hero class', () => {
  for (const gone of [/\.tab\b/, /\.bevel:disabled/, /\.belfy(?![\w-])/, /--s(1|8|9|10|11)\b/]) assert.doesNotMatch(css, gone, String(gone));
  assert.doesNotMatch(html, /class="(?:[^"]* )?belfy[" ]/);
});

test('app.js names each top level thing once: no second settle', () => {
  const names = [...js.matchAll(/^\s*(?:const|let|function)\s+(\w+)/gm)].map((m) => m[1]);
  const twice = names.filter((n, i) => names.indexOf(n) !== i && ['settle', 'rest', 'play', 'drag', 'pulse', 'place', 'idle', 'seat'].includes(n));
  assert.deepEqual(twice, []);
  assert.equal((js.match(/\bconst settle\b/g) || []).length, 0, 'the two different jobs have two different names');
});

test('the drag code has no window bar lookup left: no piece on the desk has a title bar', () => {
  assert.doesNotMatch(js, /querySelector\('\.window-bar'\)/);
});

const inContext = (text, ctx = '') => {
  const out = [];
  for (let at = 0; at < text.length;) {
    const open = text.indexOf('{', at);
    if (open < 0) break;
    let depth = 0;
    let close = open;
    for (let i = open; i < text.length; i++) {
      if (text[i] === '{') depth++;
      if (text[i] === '}' && --depth === 0) { close = i; break; }
    }
    const head = text.slice(at, open).trim();
    const body = text.slice(open + 1, close);
    if (head.startsWith('@media') || head.startsWith('@supports')) out.push(...inContext(body, `${ctx}${head} `));
    else if (!head.startsWith('@')) out.push(`${ctx}${head}`);
    at = close + 1;
  }
  return out;
};

test('a selector is written once in each place: no rule is split in two, even if the halves would add up the same', () => {
  const seen = inContext(shipped['style.css']);
  assert.deepEqual(seen.filter((r, i) => seen.indexOf(r) !== i), []);
});

test('the 48rem layout lives in one plain media block, and every height-gated 48rem block has a gate of its own that all of its rules carry', () => {
  const bodies = blocks(shipped['style.css'], '@media (min-width:48rem){');
  const gate = (rule) => rule.match(/^\s*(:where\(:root[^ ]*\)) /)?.[1];
  const gated = bodies.filter((body) => gate(body));
  assert.equal(bodies.length - gated.length, 1, 'one plain block');
  const gates = gated.map((body) => body.trim().split('\n').map((rule) => gate(rule)));
  for (const rules of gates) assert.deepEqual([...new Set(rules)].length, 1, 'every rule in a gated block carries the same gate');
  assert.equal(new Set(gates.map((rules) => rules[0])).size, gates.length, 'two blocks never share a gate, they would be one block');
});
