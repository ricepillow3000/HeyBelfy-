import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, js, sections } from './source.mjs';

const tags = (text, tag) => [...text.matchAll(new RegExp(`<${tag}\\b([^>]*)>([\\s\\S]*?)</${tag}>`, 'g'))].map((m) => ({ attrs: m[1], body: m[2], text: m[2].replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<[^>]+>/g, '').replace(/&#9654;/, '').replace(/\s+/g, ' ').trim() }));
const parts = sections();
const by = (cls) => parts.find((p) => p.cls === cls)?.html ?? '';

test('the page is three sections in the join-first order: hero with the live Belfy, what she does, a note from John', () => {
  assert.deepEqual(parts.map((p) => p.cls), ['hero', 'meet', 'note']);
  assert.match(html, /<\/main>\s*<footer class="foot"/, 'a small footer follows');
  assert.equal((html.match(/<footer/g) || []).length, 1);
});

test('the hero shows the headline, one line, the email box with the pink join pill and the see the alarm link, all before the cards', () => {
  const hero = by('hero');
  assert.doesNotMatch(hero, /eyebrow/);
  assert.equal(tags(hero, 'h1').length, 1);
  assert.match(tags(hero, 'h1')[0].text, /companion/, 'the headline says what she is');
  assert.equal((hero.match(/<p class="lede">/g) || []).length, 1, 'one lede line');
  const form = hero.match(/<form[\s\S]*?<\/form>/)?.[0] ?? '';
  const email = form.match(/<input[^>]*type="email"[^>]*>/)?.[0] ?? '';
  assert.match(email, /name="email"/);
  assert.match(email, /\srequired(\s|>)/);
  assert.match(form, /<button class="glossy button button-main" type="submit"><i class="pill-shine" aria-hidden="true"><\/i>join the waitlist<\/button>/);
  assert.match(form, /<a class="see-alarm" href="#alarm">see the alarm<\/a>/);
  assert.doesNotMatch(hero, /pixel-note/, 'the download first story left the first screen, so the taskbar never half cuts it');
});

test('there is one join form, in the hero, and one join button in the taskbar', () => {
  assert.equal((html.match(/<form\b/g) || []).length, 1);
  assert.equal((by('hero').match(/<form\b/g) || []).length, 1);
  for (const f of html.match(/<form[\s\S]*?<\/form>/g)) {
    assert.match(f, /class="waitlist"/);
    assert.match(f, /action="\/api\/waitlist" method="post"/);
    assert.match(f, /<div class="hp" aria-hidden="true">/, 'the trap field stays');
    assert.match(f, /<p class="form-note" id="note-hero" role="status" aria-live="polite"><\/p>/);
    assert.equal((f.match(/<input\b/g) || []).length, 2, 'only the email and the trap');
  }
  assert.equal((html.match(/class="glossy join-now"/g) || []).length, 1);
  const ids = [...html.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]);
  assert.deepEqual(ids.filter((id, i) => ids.indexOf(id) !== i), [], 'no id is used twice');
  const labels = [...html.matchAll(/<label[^>]*\sfor="([^"]+)"/g)].map((m) => m[1]);
  for (const id of labels) assert.ok(ids.includes(id), `label for ${id} points at a real field`);
  assert.equal(labels.filter((l) => /email/.test(l)).length, 1, 'the email field has a label');
  for (const form of html.match(/<form class="waitlist"[\s\S]*?<\/form>/g)) {
    const [, target] = form.match(/<label class="sr" for="([^"]+)">Email<\/label>/);
    const [, own] = form.match(/<input id="([^"]+)" name="email"/);
    assert.equal(target, own, `each form's label points at the email field in its own form, not at the other form's (${target} against ${own})`);
  }
});

test('John 2026-12-23, she never talks: one big Belfy in her bubble, no words beside her, no software window and no tabs, and a screen reader still hears her mood', () => {
  const hero = by('hero');
  assert.equal((hero.match(/class="win-logo"/g) || []).length, 1);
  assert.equal(hero.match(/class="window(?:\s[^"]*)?"/g), null, 'John 2026-12-22: no window in the hero, the Explorer box is gone');
  assert.equal((html.match(/<svg[^>]*viewBox="0 0 200 200"/g) || []).length, 1, 'one Belfy only');
  assert.doesNotMatch(hero, /class="caption"|Concept|belfy\.riv,/, 'no file name line and no concept line');
  assert.match(hero, /<p class="sr status" role="status">mood: <strong class="mood">happy</, 'her mood is read out, not shown');
  assert.doesNotMatch(hero, /role="tab/);
});

test('John 2026-12-23: what she does is four rooms, each a pixel drawing (2026-12-25) with one title: the bedroom first, then desk, hallway and shelf in one row, and no stock step row', () => {
  const rooms = tags(by('meet'), 'article').filter((c) => /<h3 id="(?:alarm|desk|door|shelf)-title"/.test(c.body));
  assert.deepEqual(rooms.map((c) => c.body.match(/src="img\/room-(\w+)\.svg"/)?.[1]), ['bed', 'desk', 'door', 'shelf']);
  for (const c of rooms) assert.equal(tags(c.body, 'h3').length, 1);
  assert.match(rooms[0].body, /class="glossy button ring-btn"/, 'the alarm card has the one thing to press');
  assert.deepEqual(rooms.map((c) => tags(c.body, 'h3')[0].text), ['she\'d hide and hum till you find her', 'she\'d nudge you, then do her own thing', 'she\'d say hi when you get home', 'she\'d watch over the room from up high']);
  assert.equal(tags(html.match(/<div class="day">[\s\S]*?<\/article>\s*<\/div>/)[0], 'article').length, 3, 'the row holds the three small rooms');
});

test('John\'s note is one notepad window: a short letter, his whole letter in the open, the signature and the founder link', () => {
  const note = by('note');
  assert.equal((note.match(/class="window win-founder/g) || []).length, 1);
  assert.match(note, /<span class="window-name">notes<\/span>/);
  const letter = note.match(/<div class="letter">([\s\S]*?)<\/div>\s*<div class="byline">/)[1];
  assert.ok(tags(letter, 'p').length >= 10, 'every paragraph of the letter is there, none hidden');
  assert.doesNotMatch(note, /<details|<summary|read the whole note/, 'no expander, nothing hidden');
  assert.doesNotMatch(note, /class="signature"/);
  assert.match(note, /<a class="founder"[^>]*github\.com\/ricepillow3000/);
  assert.equal((note.match(/class="stick tape stick-/g) || []).length, 3, 'three taped seal photos on the note: a mirrored pair on top and one below on the left');
});

test('the footer is plain small text with the licences button', () => {
  const foot = html.match(/<footer[\s\S]*<\/footer>/)[0];
  assert.doesNotMatch(foot, /class="window/, 'no window in the footer');
  assert.match(foot, /<details class="licences">\s*<summary class="bevel">licences<\/summary>/);
  for (const f of ['OFL-figtree.txt', 'OFL-geistmono.txt', 'OFL-inter.txt']) assert.match(foot, new RegExp(`href="licenses/${f}"`));
});

test('everything the redesign cut is gone from the page: top 8, ticker, middle call band, desktop icons, second seals, ocean, whiteboard, settings, extra notes', () => {
  for (const gone of ['top8', 'class="ticker', 'cta-band', 'class="icons"', 'belfy-peek', 'win-ocean', 'win-board', 'win-readme', 'gadget', 'godot-note', 'class="gutter', 'class="zig', 'role="switch"', 'class="side', 'build-log', 'mini-win', 'px-art', 'class="pf-', 'ocean.gif', 'class="hello"', 'dl-bar', 'class="secrets"', 'class="tray"><span class="secrets']) {
    assert.ok(!html.includes(gone), `${gone} is still in the page`);
  }
  assert.doesNotMatch(html, /class="[^"]*\bsecret\b/, 'no hidden secret pieces');
});

test('the secrets game is gone from the code too: no counter, no saved list, no pet count', () => {
  for (const gone of ['secret', 'SECRETS', 'heybelfy-pets', 'showSecrets', 'tally', 'prize', '#ways', 'react(']) {
    assert.ok(!js.includes(gone), `${gone} is still in app.js`);
  }
  for (const gone of [/\bticker/, /\btop8\b/, /\bt8\b/, /\bdownload/, /\bgutter/, /\bzig-row/, /\bocean/, /\bwater\b/, /\baway\b/]) {
    assert.doesNotMatch(js, gone, `${gone} is still in app.js`);
  }
});
