import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readdirSync } from 'node:fs';
import { html, js, sections } from './source.mjs';
import { declared, rulesIn } from './css.mjs';

const hero = sections().find((s) => s.cls === 'hero').html;
const sheet = html.match(/<article class="tile tile-stickers[\s\S]*?<\/article>/)[0];
const NAMES = ['babyseal', 'harbor', 'sandseal', 'furpup', 'ribbonpup', 'spottedpup', 'hoodedpup', 'alarm', 'swimseal'];
const stickers = [...sheet.matchAll(/<button class="gif"[^>]*>[\s\S]*?<\/button>/g)].map((m) => m[0]);

test('HB-99: every toy is a real button with a name, the mine that took over from the ball too', () => {
  const toys = [...html.matchAll(/<(\w+) [^>]*class="toy [^"]*"[^>]*>/g)];
  assert.equal(toys.length, 9);
  for (const [tag, name] of toys.map((m) => [m[1], m[0]])) {
    assert.equal(tag, 'button', name);
    assert.match(name, /type="button"/);
    assert.match(name, /aria-label="[^"]+"/);
  }
  assert.match(html, /<button type="button" class="toy toy-mine" aria-label="[^"]*Mine[^"]*hop[^"]*"><img src="img\/toy-mine\.svg" width="32" height="32" alt="" draggable="false"/);
  for (const [, img] of html.matchAll(/class="toy [^"]*"[^>]*>(<img [^>]*>)/g)) assert.match(img, / draggable="false"/, 'a toy is a picture now, so the browser must not drag a ghost copy of it instead');
  assert.ok([...hero.matchAll(/class="toy /g)].length < toys.length, 'HB-337: the hero holds only some of them, the rest are spread over the page');
});

test('John 2026-12-23: the stickers sit in their own window now, so they stay put, and the photo folders, the time machine, and the small drawn seal share the one drag helper', () => {
  assert.match(js, /const PIECES = '\.hero \.toy, \.hero \.time-machine, \.px-seal';/, 'the stickers and the toys under them just answer a tap');
  assert.match(js, /querySelectorAll\(PIECES\)\.forEach\(wander\)/);
  assert.match(html, /<img class="px-seal"[^>]* draggable="false"/, 'his seal is a picture, so the browser must not drag a ghost copy of it instead');
  assert.equal((js.match(/const drag = /g) ?? []).length, 1, 'one drag helper, not a copy');
});

test('HB-99, John 2026-12-23: a drag never fires the folder or the time machine that took the place of the phone', () => {
  assert.match(js, /folder\.addEventListener\('click', \(e\) => \{\s*if \(folder\.moved && e\.detail\) return;/);
  assert.match(js, /timeMachine\.addEventListener\('click', \(e\) => \{\s*if \(timeMachine\.moved && e\.detail\) return;/);
});

test('HB-99, John 2026-12-23: a finger swipe that starts on a piece still scrolls the page when it goes up or down, on the new time machine and the stickers too', () => {
  for (const sel of ['.time-machine', '.px-seal', '.toy']) {
    const rule = rulesIn().filter((r) => r.sels.some((s) => s === sel || s.endsWith(` ${sel}`) || s.split(',').includes(sel))).find((r) => r.decls['touch-action']);
    assert.equal(rule?.decls['touch-action'], 'pan-y', `${sel} keeps vertical scroll`);
    assert.equal(rule?.decls.cursor ?? declared(sel).cursor, 'grab', `${sel} shows a grab hand`);
  }
  for (const still of ['.gif', '.gif img,.gif video']) assert.equal(declared(still)['touch-action'], undefined, `${still} stays put, so a swipe on it is a plain page scroll`);
  assert.notEqual(declared('.time-machine canvas')['touch-action'], 'none', 'the moving picture covers the button, so a finger lands on it, and it has to let the page scroll too');
  assert.deepEqual(rulesIn().filter((r) => r.decls['touch-action'] === 'none').map((r) => r.sels.join()), ['.win-logo'], 'only Belfy herself holds a finger, no toy or sticker does');
});

test('HB-99: the stickers play on their own, as muted looping videos that start once their window is on screen', () => {
  assert.equal(stickers.length, 9);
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
  assert.match(js, /!gifsSeen\) return/, 'a video waits until its window is on screen, so a phone never loads nine of them at the start');
  assert.match(js, /if \(still\.matches\)/, 'reduced motion keeps the stills');
  assert.doesNotMatch(js, /aria-pressed.{0,40}gif|dataset\.gif|toggle\(\)/, 'no tap to play left');
  assert.doesNotMatch(html, /aria-pressed="false" aria-label="[^"]*" data-/);
});

test('John 2026-12-23: the stickers moved to their own window down the page, so the email comes first and is a few Tabs away, not a dozen (2026-12-26: the light and dark switch is one of them)', () => {
  assert.doesNotMatch(hero, /class="gif/, 'no sticker is left in the hero');
  assert.ok(html.indexOf('id="email"') < html.indexOf('class="gif"'));
  const before = html.slice(html.indexOf('<body>'), html.indexOf('id="email"')).match(/<(?:a|button|input|summary)\b/g).length - 1;
  assert.ok(before <= 5, `${before} stops before the email box`);
});

