import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, js, sections } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';

const px = (v) => (v?.endsWith('rem') ? parseFloat(v) * 16 : parseFloat(v));

test('the first screen says what Belfy is in one short line and has one big pink join button, the biggest button there', () => {
  const hero = sections().find((s) => s.cls === 'hero').html;
  assert.match(hero, /<h1[^>]*>a tiny seal companion who cheers you on<\/h1>/);
  assert.match(declared('.glossy.button-main').background, /var\(--pink\) 50%/);
  assert.equal(px(declaredAt('.glossy', 23.4).height), 44, 'on a phone the pill itself is 44px tall, a full tap target');
  assert.equal(px(declaredAt('.glossy', 90).height), 40, 'heyclicky is 40px on a laptop');
  for (const alone of ['.hero-copy .button-main', '.hero-copy .button-soft']) {
    assert.deepEqual(Object.keys(declaredAt(alone, 90)).filter((k) => /^(font|min-height|height|padding)/.test(k)), [], `${alone} has no size of its own, so the pill labels match`);
  }
  assert.match(hero, /<button class="glossy button button-main" type="submit"><i class="pill-hit" aria-hidden="true"><\/i><i class="pill-shine" aria-hidden="true"><\/i>join the waitlist<\/button>/);
  assert.doesNotMatch(declaredAt('.button-soft', 23.4).display ?? '', /none/, 'see the alarm stays on phones, the pill is one of the three');
});

test('every section says plainly what it is, with a plain title', () => {
  for (const tag of html.match(/<(section|footer)\b[^>]*>/g)) assert.match(tag, /aria-label|aria-labelledby/, `${tag} needs a plain name`);
  for (const h of ['what she does', 'by your bed', 'on your desk', 'up on your shelf', 'by your door', 'notes from John', 'join the waitlist']) assert.ok(html.includes(`>${h}<`), `a plain title: ${h}`);
  const names = [...html.matchAll(/aria-label="([^"]+)"/g)].map((m) => m[1]).filter((n) => !/^(Email|close sticker)$/.test(n));
  assert.deepEqual(names.filter((n, i) => names.indexOf(n) !== i), [], 'no two landmarks share a name');
});

test('every pressable thing looks pressable: a button look, and the hero toys say what they are in their labels', () => {
  for (const cls of ['song', 'ring-btn', 'button']) assert.match(html, new RegExp(`class="(glossy|bevel)[^"]*\\b${cls}\\b`), `${cls} wears a button look`);
  assert.ok(declared('.glossy')['box-shadow'], 'every pill has the raised lift');
  assert.match(html, /aria-label="matterhorn: a mountain you can move\. press it to plant a flag"/);
  assert.match(html, /<p class="nokia-note" id="nokia-note" role="status">press me: time capsule<\/p>/);
});

test('every button and link has words or a label, so nothing is a mystery', () => {
  const things = html.match(/<(button|a)\b[^>]*>[\s\S]*?<\/\1>/g);
  assert.ok(things.length > 15);
  for (const t of things) {
    const label = /aria-label="[^"]+"/.test(t.match(/^<[^>]*>/)[0]);
    const words = t.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<[^>]+>/g, '').replace(/&times;/g, 'x').trim();
    assert.ok(label || words.length > 0, `${t.slice(0, 80)} has no words and no label`);
  }
  assert.doesNotMatch(html.replace(/<svg class="toy [^>]*>/g, ''), /role="button"/, 'no role button but on the four draggable toys, which are focusable pictures you can move with the arrow keys');
  assert.equal((html.match(/<svg class="toy [^>]*role="button" tabindex="0" aria-label="[^"]+"/g) || []).length, 4, 'each toy has a name and a place in the tab order');
});

test('nothing important hides behind hover, double click, long press or typing: those only ever add a bonus', () => {
  assert.doesNotMatch(js, /dblclick|mouseenter|mouseover|touchhold|longpress/);
  for (const r of rulesIn()) {
    for (const sel of r.sels.filter((s) => /:hover/.test(s))) {
      if (sel === '.tile:hover .shadow') {
        assert.deepEqual(Object.keys(r.decls), ['scale'], 'her shadow only breathes a little');
        assert.ok(parseFloat(r.decls.scale) <= 1.2, 'gently');
        continue;
      }
      if (sel === '.tile:hover') {
        assert.deepEqual(Object.keys(r.decls), ['transform'], 'a card only lifts on hover');
        assert.ok(parseFloat(r.decls.transform.match(/translateY\((-?[\d.]+)px\)/)[1]) >= -4, 'by a few pixels at most, it never moves out of reach');
        continue;
      }
      const hide = sel.includes('.glossy') ? /^(display|visibility|height|width|max-height|translate|scale)$/ : /^(display|visibility|opacity|height|width|max-height|translate|scale)$/;
      assert.deepEqual(Object.keys(r.decls).filter((k) => hide.test(k)), [], `${sel} reveals or hides things on hover`);
      if (sel.includes('.glossy')) assert.equal(r.decls.opacity, '.8', 'a pill only dims a little on hover, like heyclicky, and never disappears');
    }
  }
  for (const form of html.match(/<form[\s\S]*?<\/form>/g)) assert.doesNotMatch(form, /matterhorn/);
});

test('each join form is one email box, one big button and plain words when it goes wrong, and the taskbar join always reaches the last one', () => {
  for (const form of html.match(/<form[\s\S]*?<\/form>/g)) {
    const fields = form.match(/<(input|select|textarea)\b[^>]*>/g).filter((f) => !/name="website"/.test(f));
    assert.equal(fields.length, 1, 'one field');
    assert.match(fields[0], /type="email"/);
    assert.match(fields[0], /\srequired(\s|>)/);
    assert.doesNotMatch(form, /<select/);
    assert.match(form, /<button class="glossy button button-main" type="submit"><i class="pill-hit" aria-hidden="true"><\/i><i class="pill-shine" aria-hidden="true"><\/i>join the waitlist<\/button>/);
  }
  for (const text of [js.match(/BAD = '[^']*'/)[0], js.match(/show\('Something went wrong[^']*'/)[0]]) assert.doesNotMatch(text, /\b(error|invalid|exception|failed|server|status|code)\b/i, text);
  assert.match(html, /<a class="bevel join-now" href="#join">join<\/a>/);
  for (const r of rulesIn()) if (r.sels.includes('.join-now')) assert.notEqual(r.decls.display, 'none');
  assert.match(html, /<section class="join" id="join"/);
});
