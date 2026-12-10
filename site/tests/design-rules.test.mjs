import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const js = read('app.js');
const page = html.replace(/<svg[\s\S]*?<\/svg>/g, ' ');
const text = page.replace(/<!--[\s\S]*?-->/g, ' ').replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/\s+/g, ' ');
const rule = (sel) => (css.match(new RegExp(`(^|})\\s*${sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`, 'm')) || [])[2] || '';

test('no gradient backgrounds in the page styles', () => {
  assert.doesNotMatch(css, /gradient\(/, 'use one flat brand color instead of a gradient (the logo keeps its own)');
});

test('no negative letter spacing', () => {
  assert.doesNotMatch(css, /letter-spacing:\s*-/, 'drop the negative letter-spacing, keep the font as it is');
});

test('titles do not end with a period', () => {
  for (const [, t] of page.matchAll(/<h[1-3][^>]*>([\s\S]*?)<\/h[1-3]>/g)) {
    assert.doesNotMatch(t.trim(), /\.$/, `title "${t.trim()}" ends with a period: remove it`);
  }
});

test('no pink dots, pills or bordered cards', () => {
  assert.doesNotMatch(html, /class="dot"/, 'remove the little dots before each card');
  assert.doesNotMatch(css, /::after\s*\{[^}]*border-radius:\s*50%/, 'remove the dot after the brand name');
  assert.doesNotMatch(rule('.concept-label'), /background/, 'the Concept line is plain text, not a pill');
  assert.doesNotMatch(css, /border:\s*1px/, 'no 1px borders around boxes');
  assert.doesNotMatch(html, /class="cards"/, 'the four ways are a plain list, not cards');
  assert.doesNotMatch(css, /(^|[\s,}])[\w.-]*\s*li\b[^{]*\{[^}]*(border|box-shadow|background)/, 'list items stay plain: no border, shadow or background');
});

test('no blurry glow behind the hero', () => {
  assert.doesNotMatch(rule('.hero-wrap'), /box-shadow/, 'remove the glow shadow on the hero');
});

test('no banned words', () => {
  const banned = /\b(quiet|quietly|real|dependable|genuinely|steady|practical|thoughtful|meaningful|clearer|modest|reflects|broader|polished|crowded|manageable|signals)\b|this matters|well beyond|build trust|at its core|often called|no single|the result is|looking ahead|together these|what comes next|in plain terms|a real difference|the good news is|just as important|rather than simply|especially valuable|adds another layer/i;
  const hit = text.match(banned);
  assert.equal(hit, null, `banned word on the page: "${hit?.[0]}". Say it another way`);
});

test('no two-word sentences', () => {
  const short = text.split(/(?<=[.!?][”"’)]?)\s+/).map((s) => s.trim())
    .filter((s) => /[.!?][”"’)]?$/.test(s) && !/^“[^”]*”$/.test(s) && s.split(/\s+/).length <= 2);
  assert.deepEqual(short, [], 'join these short sentences onto the one before');
});

test('no dead # links', () => {
  assert.doesNotMatch(html, /href="#"/, 'remove links that go nowhere until the real ones are confirmed');
});

test('buttons press down to 0.97 and hover only on mouse devices', () => {
  assert.match(rule('.button:active'), /transform:\s*scale\(\.97\)/, 'add .button:active{transform:scale(.97)}');
  assert.match(css, /@media\s*\(hover:\s*hover\)[^{]*\{\s*\.button(:not\(:disabled\))?:hover/, 'put .button:hover inside @media (hover:hover)');
  for (const [, sel, body] of css.matchAll(/(\.button[\w-]*(?::not\([^)]*\))?:hover[^{]*)\{([^}]*)\}/g)) {
    if (/transform/.test(body)) assert.match(sel, /:not\(:active\)/, `${sel}: add :not(:active) so the hover lift never beats the .97 press`);
  }
  const rest = css.replace(/@media\s*\(hover:\s*hover\)\s*\{(?:[^{}]*\{[^}]*\})*\s*\}/g, '');
  assert.doesNotMatch(rest, /:hover/, 'every :hover rule goes inside @media (hover:hover), so touchscreens skip it');
  assert.match(css, /@media\s*\(prefers-reduced-motion:\s*reduce\)/, 'turn motion off for reduced motion');
});

test('the form shows what it is doing while it saves', () => {
  assert.match(js.replace(/\/\/.*$/gm, ''), /addEventListener\('submit'[\s\S]*Saving your spot[\s\S]*await fetch/,
    'in the submit handler, show "Saving your spot" before the fetch');
});
