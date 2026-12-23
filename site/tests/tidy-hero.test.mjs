import test from 'node:test';
import assert from 'node:assert/strict';
import { css, html, js } from './source.mjs';

test('HB-337: the page holds one pixel seal, not two', () => {
  const seals = html.match(/class="px-seal[^"]*"/g) ?? [];
  assert.equal(seals.length, 1, `found ${seals.length} px-seal sprites. Keep one and delete the other from index.html, style.css, app.js and the tests`);
  assert.doesNotMatch(css, /\bseal-r\b/, 'a seal-r rule is left in style.css. Delete every .seal-r rule');
  assert.doesNotMatch(html, /\bseal-r\b/, 'a seal-r sprite is left in index.html. Delete it');
});

test('HB-337: nothing says press me: time capsule, and the floating nokia note is gone', () => {
  for (const [where, text] of [['index.html', html], ['style.css', css], ['app.js', js]]) {
    assert.doesNotMatch(text, /press me/i, `${where} still says press me. The phone needs no label: drop the words`);
    assert.doesNotMatch(text, /nokia-note/, `${where} still names nokia-note. The bubble is gone: the phone writes under the privacy line instead`);
  }
  assert.doesNotMatch(css, /data-state=capsule/, 'style.css still styles the capsule message slot. The phone writes to .capsule-line now');
});

test('HB-337: the phone writes one small live line right after the privacy paragraph', () => {
  assert.match(html, /<p class="privacy">[\s\S]*?<\/p>\s*<p class="capsule-line" id="capsule-note" role="status"><\/p>/, 'the capsule line must sit directly after the privacy paragraph, empty, as a role=status line');
  assert.match(html, /<button class="nokia"[^>]*aria-label="[^"]*time capsule[^"]*"/i, 'the phone button keeps an aria-label saying what it does');
  const line = css.match(/\.capsule-line\{([^}]*)\}/)?.[1] ?? '';
  assert.match(line, /font-size:\.875rem/, '.capsule-line is set in the same small type as the privacy note');
  assert.match(js, /\.capsule-line/, 'app.js must write the day into .capsule-line');
});

test('HB-337: the little toys are scattered over the page, not all piled in the hero', () => {
  const where = (name) => {
    const at = html.indexOf(`toy-${name}`);
    assert.ok(at > 0, `toy-${name} is missing from index.html`);
    for (const [tag, open] of [['hero', '<section class="hero"'], ['meet', '<section class="meet"'], ['note', '<section class="note"'], ['foot', '<footer class="foot"']]) {
      const from = html.indexOf(open);
      const to = html.indexOf('<section', from + 1) < 0 ? html.length : html.indexOf('<section', from + 1);
      if (at > from && at < (tag === 'foot' ? html.length : to)) return tag;
    }
    return 'nowhere';
  };
  const homes = new Set(['lab', 'nap', 'mirror', 'meetup', 'ball', 'bin', 'floppy', 'pc'].map(where));
  assert.ok(homes.size >= 3, `the toys only live in ${[...homes].join(', ')}. Spread them over the hero, what she does, john's note and the footer`);
  assert.ok(!homes.has('nowhere'), 'a toy sits outside every section');
});

test('HB-337: a phone keeps the hero calm: no ball and no second sprite row (John 2026-12-22: and no stickers at all)', () => {
  const phone = css.match(/@media \(min-width:22rem\) and \(max-width:47\.99rem\)\{([\s\S]*?)\n\}/)?.[1] ?? '';
  assert.doesNotMatch(phone, /toy-ball/, 'the ball crowds the phone hero. Leave it on bigger screens only');
  const grid = css.match(/@media \(min-width:21\.01rem\) and \(max-width:37\.49rem\) and \(min-height:44rem\)\{([\s\S]*?)\n\}/)?.[1] ?? '';
  assert.doesNotMatch(grid, /toy-ball/, 'the ball crowds the phone hero. Leave it on bigger screens only');
});

test('HB-344: on a laptop half the photo stickers drift down the page instead of stacking in two hero columns', () => {
  const block = css.match(/@media \(min-width:80rem\) and \(min-height:35rem\)\{([^@]*)\}/)?.[1] ?? '';
  const tops = [...block.matchAll(/\.gifs \.gif:nth-child\((\d)\)\{[^}]*top:([\d.]+)%/g)].map((m) => Number(m[2]));
  assert.equal(tops.length, 8, 'each of the eight stickers gets its own laptop spot with a top in %');
  assert.equal(tops.filter((t) => t > 100).length, 4, 'four stickers sit below the hero, in the side margins of the later sections');
  assert.match(block, /\.gifs\{[^}]*z-index:1/, 'John 2026-12-22, replicate nostalgiasoup: the sticker layer sits above the next sections so the drifting stickers are not hidden, and the notes window beside the hero still takes clicks');
});

test('HB-345: the stickers look random, not two tidy columns: each sits its own distance from the edge, some far in, with uneven gaps going down', () => {
  const block = css.match(/@media \(min-width:80rem\) and \(min-height:35rem\)\{([^@]*)\}/)?.[1] ?? '';
  const spots = [...block.matchAll(/\.gifs \.gif:nth-child\(\d\)\{(left|right):([\d.]+)rem;top:([\d.]+)%/g)].map((m) => ({ side: m[1], inset: m[2], top: Number(m[3]) }));
  const low = spots.filter((s) => s.top > 100).sort((a, b) => a.top - b.top);
  assert.equal(low.length, 4);
  assert.equal(new Set(spots.map((s) => s.inset)).size, spots.length, 'every sticker sits a different distance from its edge, so they never line up');
  const insets = spots.map((s) => Number(s.inset));
  assert.ok(Math.max(...insets) - Math.min(...insets) >= 0.75, 'some stickers sit further in than others, not all hugging the edge');
  assert.ok(Math.max(...insets) <= 2.5, 'John 2026-12-22, replicate nostalgiasoup: the windows fill the middle, so every sticker fits the 150px margin of a 1280 laptop');
  const gaps = low.slice(1).map((s, i) => s.top - low[i].top);
  assert.equal(new Set(gaps).size, gaps.length, 'the gaps going down the page are uneven, not a steady beat');
});

test('HB-346: the drifting stickers are the four phones hide, marked drift, never dragged, and none hugs the glass edge', () => {
  const stickers = [...html.matchAll(/<button class="gif( drift)?"/g)].map((m) => !!m[1]);
  assert.deepEqual(stickers.map((d, i) => (d ? i + 1 : 0)).filter(Boolean), [3, 4, 5, 7], 'mark stickers 3, 4, 5 and 7 with class="gif drift": the same four a phone hides');
  assert.match(js, /const PIECES = '\.hero \.gif:not\(\.drift\), /, 'a drifting sticker sits down the page, so dragging it would throw it back into the hero. Leave it out of PIECES');
  const block = css.match(/@media \(min-width:80rem\) and \(min-height:35rem\)\{([^@]*)\}/)?.[1] ?? '';
  for (const m of block.matchAll(/\.gifs \.gif:nth-child\((\d)\)\{(?:left|right):([\d.]+)rem;top:([\d.]+)%/g)) {
    assert.ok(Number(m[2]) >= 1.5, `sticker ${m[1]} sits ${m[2]}rem from the edge, under the curved glass. Keep 1.5rem or more`);
    assert.equal(Number(m[3]) > 100, [3, 4, 5, 7].includes(Number(m[1])), `sticker ${m[1]}: only stickers 3, 4, 5 and 7 drift below the hero`);
  }
});
