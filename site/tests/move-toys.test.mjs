import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readdirSync } from 'node:fs';
import { html, css, js, sections } from './source.mjs';
import { declared, rulesIn } from './css.mjs';

const hero = sections().find((s) => s.cls === 'hero').html;
const NAMES = ['babyseal', 'harbor', 'sandseal', 'furpup', 'nap', 'whiskers', 'kitty', 'alarm'];
const stickers = [...hero.matchAll(/<button class="gif(?: drift)?"[^>]*>[\s\S]*?<\/button>/g)].map((m) => m[0]);

test('HB-99: every toy is a real button with a name, the ball too', () => {
  const toys = [...html.matchAll(/<(\w+) [^>]*class="toy [^"]*"[^>]*>/g)];
  assert.equal(toys.length, 8);
  for (const [tag, name] of toys.map((m) => [m[1], m[0]])) {
    assert.equal(tag, 'button', name);
    assert.match(name, /type="button"/);
    assert.match(name, /aria-label="[^"]+"/);
  }
  assert.match(html, /<button type="button" class="toy toy-ball" aria-label="[^"]*bounce[^"]*"><svg /);
  assert.ok([...hero.matchAll(/class="toy /g)].length < toys.length, 'HB-337: the hero holds only some of them, the rest are spread over the page');
});

test('HB-99: the toys, the Nokia, the pixel seals and the matterhorn all use the one drag helper', () => {
  assert.match(js, /const PIECES = '\.hero \.gif:not\(\.drift\), \.hero \.toy, \.hero \.nokia, \.hero \.px-seal';/, 'HB-337: only the hero pieces are dragged, the scattered toys just answer a tap');
  assert.match(js, /querySelectorAll\(PIECES\)\.forEach\(wander\)/);
  assert.match(js, /movable\(mountain\)/);
  assert.match(js, /wander\(canvas\)/, 'the Rive seal that replaces a pixel seal stays draggable');
  assert.equal((js.match(/const drag = /g) ?? []).length, 1, 'one drag helper, not a copy');
});

test('HB-99: a drag never fires the folder or the Nokia action', () => {
  assert.match(js, /folder\.addEventListener\('click', \(e\) => \{\s*if \(folder\.moved && e\.detail\) return;/);
  assert.match(js, /nokia\.addEventListener\('click', \(e\) => \{\s*if \(nokia\.moved && e\.detail\) return;/);
});

test('HB-99: a finger swipe that starts on a piece still scrolls the page when it goes up or down', () => {
  for (const sel of ['.nokia', '.px-seal', '.toy', '.gifs .gif']) {
    const rule = rulesIn().filter((r) => r.sels.some((s) => s === sel || s.endsWith(` ${sel}`) || s.split(',').includes(sel))).find((r) => r.decls['touch-action']);
    assert.equal(rule?.decls['touch-action'], 'pan-y', `${sel} keeps vertical scroll`);
    assert.equal(rule?.decls.cursor ?? declared(sel).cursor, 'grab', `${sel} shows a grab hand`);
  }
  assert.equal(declared('.mountain')['touch-action'], 'none', 'the matterhorn keeps its own touch rule, its sounds depend on it');
});

test('HB-99: the stickers play on their own, as muted looping videos that start after the page has loaded', () => {
  assert.equal(stickers.length, 8);
  for (const button of stickers) {
    const name = button.match(/data-video="gif\/(\w+)"/)?.[1];
    assert.ok(NAMES.includes(name), button);
    assert.doesNotMatch(button, /aria-pressed|data-gif/);
    assert.match(button, new RegExp(`<img [^>]*src="gif/${name}\\.webp"`), 'the still shows first and stays for reduced motion');
    for (const kind of ['webm', 'mp4', 'webp']) assert.ok(existsSync(new URL(`../gif/${name}.${kind}`, import.meta.url)), `${name}.${kind}`);
    assert.match(button, /aria-label="[^"]+ GIF"/, 'the label says GIF');
  }
  assert.deepEqual(readdirSync(new URL('../gif/', import.meta.url)).sort(), NAMES.flatMap((n) => [`${n}.mp4`, `${n}.webm`, `${n}.webp`]).sort(), 'no heavy .gif files are left');
  assert.match(js, /createElement\('video'\)/);
  for (const flag of ['muted: true', 'loop: true', 'playsInline: true', 'autoplay: true']) assert.ok(js.includes(flag), flag);
  assert.match(js, /const startRive = \(\) => \{\s*roll\(\);/, 'the videos start with the rest of the extras, after the load event');
  assert.match(js, /if \(still\.matches\)/, 'reduced motion keeps the stills');
  assert.doesNotMatch(js, /aria-pressed.{0,40}gif|dataset\.gif|toggle\(\)/, 'no tap to play left');
  assert.doesNotMatch(html, /aria-pressed="false" aria-label="[^"]*" data-/);
});

test('HB-99: the stickers sit last in the hero, so the email is a few Tabs away, not a dozen', () => {
  assert.match(hero.trimEnd(), /<\/div>\s*<\/section>$/);
  assert.ok(hero.lastIndexOf('<div class="gifs">') > hero.lastIndexOf('<div class="capsule">'), 'the sticker row comes after every other piece');
  assert.ok(hero.indexOf('<div class="gifs">') > hero.indexOf('id="email"'));
});

test('HB-337: short phones get four stickers, in one row that takes its own space', () => {
  const short = rulesIn(css.slice(css.indexOf('@media (max-width:37.49rem) and (max-height:43.99rem)'))).find((r) => r.sels.includes('.gifs'));
  assert.ok(css.includes('@media (max-width:37.49rem) and (max-height:43.99rem){'), 'a short phone rule exists');
  assert.equal(short?.decls.display, 'flex');
  assert.equal(short?.decls.position, 'static');
  assert.match(css, /@media \(max-width:37\.49rem\) and \(max-height:43\.99rem\)\{[^@]*\.gifs \.gif:nth-child\(3\),\.gifs \.gif:nth-child\(4\),\.gifs \.gif:nth-child\(5\),\.gifs \.gif:nth-child\(7\)\{display:none\}/);
});
