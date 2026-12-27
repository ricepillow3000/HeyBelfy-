import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, sections } from './source.mjs';
import { declared } from './css.mjs';
import { resolve, ratio } from './colour.mjs';

const FACES = { hero: ['var(--desk)'] };
const text = (sel) => declared(sel).color ?? declared('a').color;
const heroText = declared('.hero').color;
const shown = (sel, s) => (text(sel) === 'inherit' && s === 'hero' ? heroText : text(sel));

const links = (part) => [...part.matchAll(/<a\b([^>]*)>/g)].map((m) => ({ cls: m[1].match(/class="([^"]*)"/)?.[1] ?? '', before: part.slice(0, m.index) }));

test('every plain link in the hero takes the colour of the words around it: white on the blue desk, navy in the laptop welcome window (John 2026-12-23)', () => {
  assert.equal(text('.privacy a'), 'inherit');
  for (const face of FACES.hero) {
    const flat = ratio(resolve(heroText), resolve(face));
    assert.ok(flat >= 4.5, `hero link on ${face}: ${flat.toFixed(2)}`);
  }
});

test('every link on the page has a colour that holds 4.5 to 1 on the face behind it', () => {
  const checks = [];
  for (const s of sections()) {
    for (const link of links(s.html)) {
      if (/glossy|bevel/.test(link.cls)) continue;
      const at = link.before.lastIndexOf('<p class="privacy">');
      const inPrivacy = at >= 0 && !link.before.slice(at).includes('</p>');
      const faces = s.cls === 'hero' ? FACES.hero : ['var(--white)', 'var(--icy)'];
      const colour = inPrivacy ? shown('.privacy a', s.cls) : link.cls.includes('founder') ? declared('.founder').color : shown(link.cls ? `.${link.cls.split(/\s+/)[0]}` : 'a', s.cls);
      checks.push([s.cls, link.cls, colour, faces]);
      for (const face of faces) assert.ok(ratio(resolve(colour), resolve(face)) >= 4.5, `${s.cls} link ${link.cls || 'a'} ${colour} on ${face}`);
    }
  }
  assert.ok(checks.length >= 2, `${checks.length} links looked at`);
  const foot = html.slice(html.indexOf('<footer'), html.indexOf('</footer>'));
  assert.ok(links(foot).length >= 3);
  assert.ok(ratio(resolve(declared('.credits a').color), resolve(declared('.foot').background)) >= 4.5, 'footer links are white on the deep blue footer');
});
