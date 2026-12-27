import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { blocks, css, frame, html, js, sections } from './source.mjs';
import { declared, declaredAt, rulesIn } from './css.mjs';

const px = (v) => parseFloat(v) * (v.endsWith('rem') ? 16 : 1);
const desk = blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n');
const DRAWN = [...html.matchAll(/<(?:button|a|summary) class="(drawn[^"]*)"[^>]*><img src="img\/([\w-]+)\.svg" width="(\d+)" height="(\d+)" alt="([^"]*)">/g)].map((m) => ({ at: m.index, art: m[2], w: +m[3], h: +m[4] }));
const spot = ({ at, art }) => {
  if (art === 'join-round') return '.join-row .drawn';
  if (art === 'join-square') return at > html.indexOf('class="gallery-foot"') ? '.gallery-foot .drawn' : '.drawn';
  return { 'read-notes': '.drawn-notes', song: '.drawn.song', 'ring-alarm': '.ring-btn', play: '.play' }[art];
};
const sizes = (d) => {
  const base = declared('.drawn').width;
  const tablet = declaredAt(spot(d), 60).width ?? base;
  return [declaredAt(spot(d), 23.4).width ?? base, tablet, declared(spot(d), desk).width ?? tablet].map((width) => {
    const wide = px(width.match(/[\d.]+rem/)[0]);
    return { wide, tall: wide * d.h / d.w };
  });
};

test('the first screen says what Belfy is in one short line and has one drawn join button that sends the form, bigger than the quiet link beside it', () => {
  const hero = sections().find((s) => s.cls === 'hero').html;
  assert.match(hero, /<h1[^>]*>a floating companion, not a chatbot<\/h1>/);
  assert.equal((hero.match(/img\/join-/g) ?? []).length, 1, 'one join, not two');
  assert.match(hero, /<button class="drawn" type="submit"><img src="img\/join-round\.svg" width="\d+" height="\d+" alt="join the waitlist"><\/button>/);
  for (const { wide } of sizes(DRAWN.find((d) => d.art === 'join-round'))) assert.ok(wide > px(declared('.see-alarm .ink').width), `the join is ${wide}px wide`);
  assert.doesNotMatch(declaredAt('.see-alarm', 23.4).display ?? '', /none/, 'see the alarm stays on phones as a quiet link');
});

test('John 2026-12-27: every drawn button on the page is 44px tall or more, on a phone, a tablet and a laptop', () => {
  assert.equal(DRAWN.length, (html.match(/class="drawn[ "]/g) ?? []).length, 'every drawn button is looked at');
  assert.equal(declared('.drawn img').height, 'auto', 'a drawing keeps its shape, so its width sets its height');
  const short = [];
  for (const d of DRAWN) {
    if (/^(privacy|terms|licences)$/.test(d.art)) assert.ok(px(declared('.foot-links .drawn img').height) >= 44, d.art);
    else if (spot(d) !== '.gallery-foot .drawn') for (const { tall } of sizes(d)) if (tall < 44) short.push(`${d.art} is ${tall.toFixed(1)}px tall`);
  }
  assert.deepEqual(short, []);
});

test('the join drawing in the updates pop-up is 44px tall or more, like every other button', () => {
  const pop = DRAWN.find((d) => spot(d) === '.gallery-foot .drawn');
  assert.deepEqual([...new Set(sizes(pop).filter(({ tall }) => tall < 44).map(({ tall }) => `${tall.toFixed(1)}px`))], []);
});

test('every section says plainly what it is, with a plain title', () => {
  for (const tag of html.match(/<(section|footer)\b[^>]*>/g)) assert.match(tag, /aria-label|aria-labelledby/, `${tag} needs a plain name`);
  for (const h of ['what she does', 'she\'d hide and hum till you find her', 'she\'d nudge you, then do her own thing', 'she\'d watch over the room from up high', 'she\'d say hi when you get home', "john's note", 'all we need is your email']) assert.ok(html.includes(`>${h}<`), `a plain title: ${h}`);
  assert.equal((html.match(/ alt="join the waitlist"/g) ?? []).length, 3, 'every join drawing says so out loud');
  const names = [...frame.matchAll(/aria-label="([^"]+)"/g)].map((m) => m[1]).filter((n) => !/^(Email|close sticker)$/.test(n));
  assert.deepEqual(names.filter((n, i) => names.indexOf(n) !== i), [], 'no two landmarks share a name');
});

test('every pressable thing looks pressable: his drawn button with an ink edge that tilts and shrinks, and the hero toys say what they are in their labels', () => {
  for (const art of ['join-round', 'join-square', 'read-notes', 'song', 'ring-alarm', 'play', 'privacy', 'terms', 'licences']) {
    assert.ok(DRAWN.some((d) => d.art === art), `${art} is a real button or link with his drawing on it`);
    assert.match(readFileSync(new URL(`../img/${art}.svg`, import.meta.url), 'utf8'), /fill="#141C33"/, `${art} has his ink edge`);
  }
  assert.equal(declared('.drawn:active').scale, '.97');
  assert.match(declared('.drawn:not(:disabled):hover').rotate, /^-?[\d.]+deg$/);
  assert.match(html, /aria-label="matterhorn: a mountain you can move\. press it to plant a flag"/);
  assert.match(html, /<p class="capsule-line" id="capsule-note" role="status"><\/p>/);
});

test('every button and link has words or a label, so nothing is a mystery', () => {
  const things = html.match(/<(button|a)\b[^>]*>[\s\S]*?<\/\1>/g);
  assert.ok(things.length > 15);
  for (const t of things) {
    const label = /aria-label="[^"]+"/.test(t.match(/^<[^>]*>/)[0]);
    const words = t.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<img\b[^>]*? alt="([^"]*)"[^>]*>/g, '$1').replace(/<[^>]+>/g, '').replace(/&times;/g, 'x').trim();
    assert.ok(label || words.length > 0, `${t.slice(0, 80)} has no words and no label`);
  }
  assert.doesNotMatch(html, /role="button"/, 'no role button anywhere: every control is a real button or link');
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
      if (sel.includes('.glossy')) assert.equal(r.decls.opacity, '.8', 'a pill only dims a little on hover and never disappears');
    }
  }
  for (const form of html.match(/<form[\s\S]*?<\/form>/g)) assert.doesNotMatch(form, /matterhorn/);
});

test('each join form is one email box, one big button and plain words when it goes wrong', () => {
  for (const form of html.match(/<form[\s\S]*?<\/form>/g)) {
    const fields = form.match(/<(input|select|textarea)\b[^>]*>/g).filter((f) => !/name="website"/.test(f));
    assert.equal(fields.length, 1, 'one field');
    assert.match(fields[0], /type="email"/);
    assert.match(fields[0], /\srequired(\s|>)/);
    assert.doesNotMatch(form, /<select/);
    assert.equal((form.match(/type="submit"/g) ?? []).length, 1, 'one way to send it');
    assert.match(form, /<button class="drawn" type="submit"><img src="img\/join-round\.svg" width="\d+" height="\d+" alt="join the waitlist"><\/button>/);
  }
  for (const text of [js.match(/BAD = "[^"]*"/)[0], js.match(/"Hmm, that didn[^"]*"/)[0]]) assert.doesNotMatch(text, /\b(error|invalid|exception|failed|server|status|code)\b/i, text);
});
