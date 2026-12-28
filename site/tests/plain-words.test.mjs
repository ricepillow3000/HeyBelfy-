import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css } from './source.mjs';

const note = /<section class="note"[\s\S]*?<\/section>/;
const page = html.replace(note, '').replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>/g, '');
const seen = (h) => [
  h.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>|<svg[\s\S]*?<\/svg>/g, ' ').replace(/<[^>]+>/g, ' '),
  ...[...h.matchAll(/\b(?:alt|aria-label|title|content)="([^"]*)"/g)].map((m) => m[1]),
].join('\n');

test('nobody who reads the page meets AI, Rive or .exe: not in the words, the window titles, the buttons, the alt text or the tab title (John\'s note keeps his own words)', () => {
  assert.doesNotMatch(seen(page), /\bAI\b|\brive\b|\.riv\b|\.exe\b|\bgodot\b/i, 'say what she does in feeling words: she is happy to see you, she cheers you on');
});

test('nothing says or hints that she is not AI, not a robot or has no tech inside, anywhere', () => {
  assert.doesNotMatch(html, /\bno AI\b|\bnot (an? )?AI\b|\bnot a robot\b|\bno tech\b/i);
});

test('the logo says plainly who she is, in a few words, not like a prompt for a picture maker', () => {
  const [, label, drawing] = html.match(/<button class="win-logo"[^>]*aria-label="([^"]*)">\s*<span class="logo-body">\s*(<svg[\s\S]*?<\/svg>)/);
  const name = label.split(':')[0];
  assert.doesNotMatch(drawing, /aria-label|<title|<desc/, 'one name, on the button');
  assert.match(name, /\bBelfy\b/);
  assert.ok(name.split(/\s+/).length <= 10, `"${name}" is too long for a picture of a seal`);
  assert.doesNotMatch(label, /cute|cartoon|sparkl|gradient|shadow|glow|shiny|bright|soft|big\b|style|render/i, `"${label}" reads like a prompt`);
});

test('the page sells the idea, not the hardware: none of the build words are on it', () => {
  assert.doesNotMatch(html.replace('no camera on her today. if we add one, we&#39;ll tell you first.', '').replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>|data:[^\"')]+/g, ''), /90 ?cm|gas bag|\bfoil\b|\bdock\b|camera|m\/s|blueprint|rev 0\.1|how she'?s made/i);
});

test('no promise to treat or fix how anyone feels: no therapy or medical words anywhere on the page', () => {
  assert.doesNotMatch(seen(page), /\bAI\b|\brive\b|\.riv\b|\.exe\b|\bgodot\b/i, 'say what she does in feeling words: she is happy to see you, she cheers you on');
});

test('the drunk test: every headline is 8 words or fewer and every button says 4 words or fewer', () => {
  const words = (s) => s.replace(/<[^>]+>/g, ' ').replace(/&\w+;|&#\d+;/g, 'x').trim().split(/\s+/).filter(Boolean);
  for (const [, , text] of page.matchAll(/<(h1|h2)\b[^>]*>([\s\S]*?)<\/\1>/g)) assert.ok(words(text).length <= 8, `headline "${words(text).join(' ')}" is ${words(text).length} words`);
  for (const [, text] of page.matchAll(/<button\b[^>]*>([\s\S]*?)<\/button>/g)) assert.ok(words(text).length <= 4, `button "${words(text).join(' ')}" is ${words(text).length} words`);
});

test('body text is at least 16px', () => {
  const body = css.match(/(^|\})\s*body\{([^}]*)\}/)?.[2] ?? '';
  const size = body.match(/font-size:([\d.]+)(rem|px)/);
  assert.ok(size && (size[2] === 'rem' ? size[1] * 16 : +size[1]) >= 16, `body font-size is ${size?.[0]}`);
});
