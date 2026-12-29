import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (name) => readFileSync(new URL(`../${name}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const page = (html) => html
  .replace(/<div class="letter"[\s\S]*?(?=<div class="letter"|<\/dialog>|<\/details>)/g, '')
  .replace(/<(script|style|svg)\b[\s\S]*?<\/\1>/g, '')
  .replace(/<meta name="description" content="([^"]*)">/g, '$1\n')
  .replace(/<\/(?:p|li|h\d|div|summary|figcaption)>/g, '\n').replace(/<[^>]+>/g, '').replace(/&#39;|’/g, "'");
const said = (js) => [...js.matchAll(/"([^"\n]*)"|'([^'\n]*)'|`([^`]*)`/g)].map((m) => m[1] ?? m[2] ?? m[3]).filter((s) => /\w+ \w+ \w+/.test(s)).join('\n');
const TEXTS = Object.fromEntries([
  ...['index.html', 'privacy.html', 'terms.html', 'confirm.html'].map((f) => [f, page(read(f))]),
  ...['app.js', 'worker.js', 'email-link.js', 'email-check.js', 'confirm.js'].map((f) => [f, said(read(f))]),
]);
const PATTERNS = [
  ['a verb turned into a noun, so use the verb', /\b(?:make|makes|made|making) (?:an? )?(?:argument|decision|choice|assumption|improvement|recommendation|attempt|change)\b|\b(?:is|are) not a promise\b|\b(?:provides?|offers?|gives?) (?:an? )?(?:explanation|description|overview|understanding|assistance)\b|\bno signing up\b|\b(?:get|gets) your visit\b/i],
  ['a fancy way to dodge "is", so say "is"', /\b(?:serves?|stands?|acts?|functions?|operates?) as\b|\bboasts?\b|\brepresents? an?\b/i],
  ['a claim with nobody named, so name them', /\b(?:experts?|researchers|scientists|studies|research|critics|many people|some people) (?:say|says|claim|claims|show|shows|suggest|suggests|believe|agree|found|find)\b|\((?:study|source|research)\)|it is (?:said|believed|known)/i],
  ['words that announce the point, so just say it', /\bimportant to note\b|\bworth noting\b|\bnote that\b|\bin conclusion\b|\bthis (?:page|section) (?:says|explains|covers|describes|tells)\b|\bin plain words\b|\bkeep in mind\b/i],
];
const SWAPS = [
  ['delete', /\b(?:remove it|ask us to remove)\b/i, ['privacy.html']],
  ['your email', /\bcode of your inbox\b/i, ['privacy.html']],
  ['homes', /\bempty place\b/i, ['index.html']],
];

test('John 2026-12-27, "5 patterns of AI writing": every word but the two notes uses plain verbs, says is, names who said it and gets to the point', () => {
  const found = [];
  for (const [file, text] of Object.entries(TEXTS)) for (const [why, bad] of PATTERNS) for (const line of text.split('\n')) if (bad.test(line)) found.push(`${file}: ${why}: ${line.trim()}`);
  assert.deepEqual(found, []);
});

test('John 2026-12-27, no swapping in a new word to dodge a repeat: one thing keeps one name', () => {
  const found = SWAPS.flatMap(([keep, bad, files]) => files.filter((f) => bad.test(TEXTS[f])).map((f) => `${f}: say ${keep}`));
  assert.deepEqual(found, []);
});

test('the check skips the notes by John and MJ and reads the rest', () => {
  assert.doesNotMatch(TEXTS['index.html'], /yurrrrrr|rooting for you/);
  assert.match(TEXTS['index.html'], /all we need is your email[\s\S]*Belfy is a prototype/);
  assert.match(TEXTS['app.js'], /tap the link in your email/);
  assert.match(TEXTS['email-link.js'], /Belfy is still being built/);
});
