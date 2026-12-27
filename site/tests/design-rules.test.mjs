import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { rulesIn, strays, declared } from './css.mjs';
import { ratio, resolve } from './colour.mjs';
import { frame } from './source.mjs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const js = read('app.js');
const page = frame.replace(/<svg[\s\S]*?<\/svg>/g, ' ');
const words = (part) => part.replace(/<!--[\s\S]*?-->/g, ' ').replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/\s+/g, ' ');
const text = words(page);
const rule = (sel) => (css.match(new RegExp(`(^|})\\s*${sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`, 'm')) || [])[2] || '';

test('John 2026-12-23: gradients stay on title bars, plus the room he asked for: her shadow on every floor and a flat tint over the room photo, and John 2026-12-27: the hard red line over the sound dish when it is off', () => {
  assert.deepEqual(strays(), ['.stage::before background', '.tile-ask .tile-body background', '.belfy-px::after background', '.speaker[aria-pressed=false] background'], 'use one flat brand color instead of a gradient');
  const [, tint, share] = declared('.tile-ask .tile-body').background.match(/^linear-gradient\(rgb\(([\d ]+)\/([\d.]+)\) 0 0\),var\(--desk\) url\(img\/place-ask\.webp\)/);
  const brightest = tint.split(' ').map((c) => c * share + 255 * (1 - share));
  assert.ok(ratio(resolve(declared('.tile-ask .tile-body').color), brightest) >= 4.5, 'the tint is one flat colour, dark enough for its words over even a white spot in the photo');
});

test('titles do not end with a period', () => {
  for (const [, t] of page.matchAll(/<h[1-3][^>]*>([\s\S]*?)<\/h[1-3]>/g)) {
    assert.doesNotMatch(t.trim(), /\.$/, `title "${t.trim()}" ends with a period: remove it`);
  }
});

test('no pink dots, pills or loose bordered boxes: only the cards and the polaroid carry the crisp 1px line', () => {
  assert.doesNotMatch(html, /class="dot"/, 'remove the little dots before each card');
  assert.deepEqual(rulesIn().filter((r) => /::after/.test(r.sels.join()) && r.decls['border-radius'] === '50%').map((r) => r.sels.join()), ['.belfy-px::after'], 'no dot after the brand name: the one round thing drawn after an element is the soft shadow under little Belfy');
  assert.doesNotMatch(rule('.concept-label'), /background/, 'the Concept line is plain text, not a pill');
  const bordered = rulesIn().filter((r) => /^1px/.test(r.decls.border ?? '') && r.sels.join() !== '.google');
  assert.deepEqual(bordered.map((r) => r.sels.join()).sort(), ['.glossy'], 'a 1px border only on the pills, which carry heyclicky\'s 1px outline');
  for (const r of bordered) assert.equal(r.decls.border, '1px solid rgb(98,98,98)', 'always the same grey line');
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

test('no two-word sentences, except the made-up chat and the name of the room photo (John 2026-12-23: the chat shows friends texting less and less)', () => {
  const ours = page.replace(/<dl class="chat"[\s\S]*?<\/dl>/, ' ').replace('>365 Bloor St. E. Liminal space<', '><');
  const short = words(ours).split(/(?<=[.!?][”"’)]?)\s+/).map((s) => s.trim())
    .filter((s) => /[.!?][”"’)]?$/.test(s) && s.split(/\s+/).length <= 2);
  assert.deepEqual(short, [], 'join these short sentences onto the one before');
});

test('no dead # links', () => {
  assert.doesNotMatch(html, /href="#"/, 'remove links that go nowhere until the real ones are confirmed');
});

test('pills press to .97 and hover only on mouse devices', () => {
  assert.match(css, /[.]glossy:active[{]transform:scale[(][.]97[)][}]/, 'a pressed pill shrinks a little, only when motion is allowed');
  assert.match(css, /@media\s*\(hover:\s*hover\)[^{]*\{\s*\.glossy(:not\(:disabled\))?:hover/, 'put .glossy:hover inside @media (hover:hover)');
  for (const [, sel, body] of css.matchAll(/(\.glossy[\w-]*(?::not\([^)]*\))?:hover[^{]*)\{([^}]*)\}/g)) {
    if (/transform/.test(body)) assert.match(sel, /:not\(:active\)/, `${sel}: add :not(:active) so the hover lift never beats the .97 press`);
  }
  const rest = css.replace(/@media\s*\(hover:\s*hover\)\s*\{(?:[^{}]*\{[^}]*\})*\s*\}/g, '');
  assert.doesNotMatch(rest, /:hover/, 'every :hover rule goes inside @media (hover:hover), so touchscreens skip it');
  assert.match(css, /@media\s*\(prefers-reduced-motion:\s*reduce\)/, 'turn motion off for reduced motion');
});

test('the form shows what it is doing while it waits', () => {
  assert.match(js.replace(/\/\/.*$/gm, ''), /addEventListener\('submit'[\s\S]*Checking your email[\s\S]*await fetch/,
    'in the submit handler, show "Checking your email" before the fetch');
});

test('no dead css: every class a rule names is worn by an element or named by the scripts, and no rule is written twice with the same margin', () => {
  const sound = readFileSync(new URL('../sound.js', import.meta.url), 'utf8');
  const worn = new Set([...(html + read('privacy.html') + read('terms.html') + read('confirm.html')).matchAll(/\sclass="([^"]*)"/g)].flatMap((m) => m[1].split(/\s+/)));
  for (const m of (js + sound).matchAll(/['"`]([\w .-]+)['"`]/g)) for (const t of m[1].split(/[\s.]+/)) worn.add(t);
  const plain = css.replace(/@keyframes[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}/g, '');
  const named = new Set([...plain.matchAll(/(?:^|[{}])\s*([^{}@]+)\{/gm)].flatMap((m) => [...m[1].matchAll(/\.([a-zA-Z][\w-]*)/g)].map((x) => x[1])));
  assert.deepEqual([...named].filter((c) => !worn.has(c)), [], 'these classes are in the css but nothing wears them');
  const margins = rulesIn(css.replace(/@media[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}/g, '')).filter((r) => r.sels.includes('.letter')).map((r) => r.decls.margin).filter(Boolean);
  assert.equal(margins.length, 1, 'the letter sets its margin once outside the phone rules');
});
