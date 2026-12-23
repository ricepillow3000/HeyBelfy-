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
      const next = [html.indexOf('<section', from + 1), html.indexOf('<footer', from + 1)].filter((i) => i > 0);
      const to = tag === 'foot' || !next.length ? html.length : Math.min(...next);
      if (at > from && at < to) return tag;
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

const spots = () => {
  const block = css.match(/@media \(min-width:80rem\) and \(min-height:35rem\)\{([^@]*)\}/)?.[1] ?? '';
  return [...block.matchAll(/\.gifs \.gif:nth-child\((\d)\)\{--side:(-?1);top:([\d.]+)rem;/g)].map((m) => ({ n: Number(m[1]), side: Number(m[2]), top: Number(m[3]) }));
};

test('HB-344, John 2026-12-23: on a laptop six of the eight stickers drift down the page, below the 42.625rem welcome window, so the first screen shows only two', () => {
  const block = css.match(/@media \(min-width:80rem\) and \(min-height:35rem\)\{([^@]*)\}/)?.[1] ?? '';
  assert.equal(spots().length, 8, 'each of the eight stickers gets its own laptop spot, a side and a top in rem from the top of the page');
  assert.equal(spots().filter((s) => s.top > 42.625).length, 6, 'six stickers sit below the hero, in the side margins of the later sections');
  assert.match(block, /\.gifs\{[^}]*z-index:1/, 'John 2026-12-22, replicate nostalgiasoup: the sticker layer sits above the next sections so the drifting stickers are not hidden, and the notes window beside the hero still takes clicks');
});

test('John 2026-12-22, "more organized": the stickers snap to two tidy margin columns like desktop icons, one middle line per side and one 10rem row grid from 4rem down', () => {
  const block = css.match(/@media \(min-width:80rem\) and \(min-height:35rem\)\{([^@]*)\}/)?.[1] ?? '';
  assert.match(block, /\.gifs \.gif\{[^}]*left:calc\(50% \+ var\(--side\) \* \(30\.625rem \+ var\(--o\)\) - var\(--gw\) \/ 2\)/, 'every sticker is centred on its side line, the same distance out from the windows');
  assert.deepEqual([...new Set(spots().map((s) => s.side))].sort(), [-1, 1], 'both margins get stickers');
  for (const s of spots()) assert.equal((s.top - 4) % 10, 0, `sticker ${s.n} top ${s.top}rem sits on the 10rem row grid`);
  assert.equal(new Set(spots().map((s) => `${s.side} ${s.top}`)).size, 8, 'no two stickers share a cell');
});

test('HB-346, John 2026-12-23: every sticker but the baby seal and the alarm clock drifts, marked drift, never dragged, and they are the ones below the hero', () => {
  const stickers = [...html.matchAll(/<button class="gif( drift)?"/g)].map((m) => !!m[1]);
  assert.deepEqual(stickers.map((d, i) => (d ? i + 1 : 0)).filter(Boolean), [2, 3, 4, 5, 6, 7], 'mark stickers 2 to 7 with class="gif drift": only the baby seal and the alarm clock stay up top');
  assert.match(js, /const PIECES = '\.hero \.gif:not\(\.drift\), /, 'a drifting sticker sits down the page, so dragging it would throw it back into the hero. Leave it out of PIECES');
  for (const s of spots()) assert.equal(s.top > 42.625, [2, 3, 4, 5, 6, 7].includes(s.n), `sticker ${s.n}: only stickers 2 to 7 drift below the hero`);
});
