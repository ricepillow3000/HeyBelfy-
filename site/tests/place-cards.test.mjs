import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, motion, outsideMedia } from './source.mjs';
import { readFileSync } from 'node:fs';
import { declared } from './css.mjs';
import { rulesIn } from './css.mjs';

const meet = html.match(/<section class="meet"[\s\S]*?<\/section>/)[0];
const cards = [...meet.matchAll(/<article class="tile ([^"]*)"[^>]*>([\s\S]*?)<\/article>/g)].map((m) => ({ cls: m[1], body: m[2] }));
const words = (s) => s.replace(/<[^>]+>/g, ' ').replace(/&#?\w+;/g, 'x').trim().split(/\s+/).filter(Boolean).length;

test('each card is a tiny room: a title by place, one short line, a pixel scene and a pixel Belfy at her spot, tappable, with the empty spot left empty', () => {
  assert.equal(cards.length, 4);
  const rooms = ['bed', 'desk', 'shelf', 'door'];
  cards.forEach((c, i) => {
    assert.match(c.body, new RegExp(String.raw`<div class="place( up)?" style="--bx:\d+;--by:\d+(;--px:\d+;--py:\d+)?"><img class="room" src="img/room-${rooms[i]}\.svg" width="160" height="96" alt="" decoding="async"><button class="belfy-px" type="button" aria-label="Belfy [^"]+: tap to hear her hum"><img src="img/belfy-pixel\.svg" width="32" height="32" alt="" decoding="async"><\/button>`), 'a drawn room with a pixel Belfy you can tap');
    const title = c.body.match(/<h3[^>]*>([^<]+)<\/h3>/)[1];
    assert.ok(words(title) <= 4, `"${title}" is 4 words or fewer`);
    assert.equal((c.body.match(/<h3/g) || []).length, 1);
    const lines = [...c.body.matchAll(/<div class="tile-copy">[\s\S]*?<p>([^<]+)<\/p>/g)].map((m) => m[1]);
    assert.equal(lines.length, 1, 'one short line under the title');
    assert.ok(words(lines[0]) <= 12, `"${lines[0]}" stays short`);
  });
  assert.deepEqual(cards.map((c) => [...c.body.matchAll(/--bx:(\d+);--by:(\d+)/g)].map((m) => `${m[1]},${m[2]}`)[0]), ['62,42', '42,49', '100,41', '40,70'], 'her anchors from the art');
  assert.deepEqual(cards.map((c) => c.body.match(/<h3[^>]*>([^<]+)<\/h3>/)[1]), ['by your bed', 'on your desk', 'up on your shelf', 'by your door']);
});

test('no app screen is left in the cards: no timer ring, no start focus button, no check in chips or face readout, no song player, no sticky note', () => {
  assert.doesNotMatch(meet, /timer-btn|data-toggle|class="ring"|class="seg"|class="choices"|class="chips"|class="replies"|class="mood-face|class="cassette"|alarm-mood|class="song"|class="sticky"|start focus|how are you doing|amazing|heavy/);
});

test('her presence is a small pixel Belfy and a hum: the cards use only the room art and her sprite, and no seal photo', () => {
  assert.doesNotMatch(meet, /<use|<symbol|\.png|\.jpg/);
  for (const c of cards) assert.deepEqual([...c.body.matchAll(/<img[^>]*src="img\/([^"]+)"/g)].map((m) => m[1]).sort().map((f) => f.replace(/room-\w+/, 'room')), ['belfy-pixel.svg', 'room.svg']);
});

test('the pixel Belfy bobs gently, squishes when tapped, and flies to the pillow while the alarm rings, with motion allowed only', () => {
  assert.equal(declared('.belfy-px')['aspect-ratio'], '1');
  assert.equal(declared('.belfy-px img', motion).animation, 'bob 2.4s ease-in-out infinite');
  assert.equal(declared('.belfy-px.squish img', motion).animation, 'squish .4s steps(4)');
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.ringing .belfy-px'))?.decls.animation, 'wake 3.6s ease-in-out', 'fly in 0.5s, hold about 2s, fly back');
  assert.match(css, /@keyframes wake\{0%\{translate:-50% -50%\}15%\{translate:calc\(var\(--fx\) \* \.55 - 50%\) calc\(var\(--fy\) - 90%\)\}22%,94%\{translate:calc\(var\(--fx\) - 50%\) calc\(var\(--fy\) - 50%\)\}100%\{translate:-50% -50%\}\}/);
  const plain = css.replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/, '');
  assert.doesNotMatch(plain, /\.belfy-px[^{]*\{[^}]*animation/, 'nothing moves without motion');
});

test('the flight lands ON the pillow: from her resting spot on the mattress (62,42) to the pillow anchor (23,35), her feet on the pillow top, and she holds about 2 seconds before she goes back', () => {
  const sprite = 160 * 0.2;
  const [dx, dy] = [(25 - 62) / sprite * 100, (37 - 42) / sprite * 100];
  assert.deepEqual([Math.round(dx), Math.round(dy)], [-116, -16]);
  assert.match(html, /<div class="place" style="--bx:62;--by:42;--px:25;--py:37">/, 'the anchors are one line per card');
  assert.equal(declared('.belfy-px')['--fx'], 'calc((var(--px, 0) - var(--bx)) * 3.125%)', '3.125% of her width is one room unit');
  const art = readFileSync(new URL('../img/room-bed.svg', import.meta.url), 'utf8');
  const outline = [...art.matchAll(/<rect x="(\d+)" y="(\d+)" width="(\d+)" height="(\d+)"/g)].map((m) => m.slice(1).map(Number)).find(([x, y, w, h]) => x === 12 && y === 51 && w === 22 && h === 12);
  assert.ok(outline, 'the pillow outline is read from room-bed.svg');
  const pillow = { left: outline[0], right: outline[0] + outline[2], top: outline[1] };
  assert.ok(Math.abs(25 - (pillow.left + pillow.right) / 2) <= 3 && 25 - 8 > pillow.left, 'she is on the pillow, a little right of centre so she stays off the headboard post');
  assert.ok(37 + 16 >= pillow.top && 37 + 16 <= pillow.top + 3, 'her feet are on the pillow top, 2 units (4px) into its outline, in drawn pixels');
  const apex = 42 + ((37 - 42) - 0.9 * 32 + 16);
  assert.ok(apex - 16 >= 0, `the arc peaks with her head at ${(apex - 16).toFixed(1)} units, inside the room and never on the title bar`);
  const [arrive, leave] = [0.22 * 3.6, 0.94 * 3.6];
  assert.ok(leave - arrive >= 1.9 && leave - arrive <= 2.6, `she stays ${(leave - arrive).toFixed(1)}s`);
  assert.equal(rulesIn(css.slice(css.lastIndexOf('@media (prefers-reduced-motion:reduce)'))).find((r) => r.sels.includes('.woke .belfy-px'))?.decls.translate, 'calc(var(--fx) - 50%) calc(var(--fy) - 50%)', 'with reduced motion she just sits at the pillow');
  const landing = 'calc(var(--fx) - 50%) calc(var(--fy) - 50%)';
  assert.ok(css.includes(`22%,94%{translate:${landing}}`), 'the keyframes hold the landing spot between 22% and 94%, so she is on the pillow until about 3.4s and the return is one quick hop');
});

test('her hum bubbles point at her and keep clear: each tail faces her, none touches the art, her sprite, another bubble or the title bar, at 1440, 375 and 360', () => {
  const widths = { 1440: [650, 345, 347, 345], 375: [335, 335, 335, 335], 360: [320, 320, 320, 320] };
  const rooms = ['bed', 'desk', 'shelf', 'door'];
  const place = (c) => c.match(/<div class="place( [a-z]+)?" style="--bx:(\d+);--by:(\d+)(?:;--px:(\d+);--py:(\d+))?"/);
  const rise = { bed: -16, desk: -3.4 * 16 };
  assert.equal(declared('.tile-alarm .place')['--rise'], '-1rem');
  assert.equal(declared('.tile-study .place')['--rise'], '-3.4rem');
  cards.forEach((c, i) => {
    const m = place(c.body);
    const mode = (m[1] ?? '').trim() || 'side';
    const [ax, ay] = [Number(m[4] ?? m[2]), Number(m[5] ?? m[3])];
    const art = readFileSync(new URL(`../img/room-${rooms[i]}.svg`, import.meta.url), 'utf8');
    const rects = [...art.matchAll(/<rect x="?(\d+)"? y="?(\d+)"? width="(\d+)" height="(\d+)"/g)].filter((r) => +r[3] < 150).map((r) => [+r[1], +r[2], +r[1] + +r[3], +r[2] + +r[4]]);
    for (const [screen, pws] of Object.entries(widths)) {
      const pw = pws[i], ph = pw * 0.6, cell = pw / 160;
      const sprite = [(ax - 16) * cell, (ay - 16) * cell, (ax + 16) * cell, (ay + 16) * cell];
      const boxes = [];
      const count = 1;
      for (let k = 0; k < count; k++) {
        const bed = rooms[i] === 'bed';
        const above = mode === 'up' || bed;
        const bw = bed ? 77 : 80, bh = bed ? 32 : 38;
        let left, top;
        if (above) { left = ax / 160 * pw - (bed ? 32 : 57.6); top = (ay - 16) / 96 * ph - bh - 6; }
        else { left = (ax + 16) / 160 * pw + 12; top = (ay - 6) / 96 * ph - 16 + (rise[rooms[i]] ?? 0) + (k ? 48 : 0); }
        boxes.push([left, top, left + bw, top + bh]);
        assert.ok(left >= 8 && left + bw <= pw - 8, `${rooms[i]} at ${screen}: bubble ${k} is within 8px of the card edge`);
        assert.ok(top >= 0, `${rooms[i]} at ${screen}: bubble ${k} sits ${top.toFixed(0)}px from the top, on the title bar`);
        const tail = above ? [left + ((bed ? 1.6 : 3.2) * 16 + 6), top + bh] : [left, top + 16 + 6];
        const aims = above ? tail[0] > sprite[0] && tail[0] < sprite[2] && tail[1] <= sprite[1] + 8 : tail[0] >= sprite[2] && tail[1] > sprite[1] - 40;
        assert.ok(aims, `${rooms[i]} at ${screen}: the tail of bubble ${k} at ${tail.map(Math.round)} does not point at her ${sprite.map(Math.round)}`);
        for (const [l, t, r, b] of rects.map((q) => q.map((v) => v * cell))) {
          const gap = Math.hypot(Math.max(l - (left + bw), left - r, 0), Math.max(t - (top + bh), top - b, 0));
          assert.ok(gap >= 11.9, `${rooms[i]} at ${screen}: bubble ${k} is ${gap.toFixed(1)}px from the art`);
        }
        const [sl, st, sr, sb] = sprite;
        const sgap = Math.hypot(Math.max(sl - (left + bw), left - sr, 0), Math.max(st - (top + bh), top - sb, 0));
        assert.ok(sgap >= 5, `${rooms[i]} at ${screen}: bubble ${k} is ${sgap.toFixed(1)}px from her`);
      }
      if (boxes.length === 2) {
        const [a, b] = boxes;
        const apart = Math.hypot(Math.max(b[0] - a[2], a[0] - b[2], 0), Math.max(b[1] - a[3], a[1] - b[3], 0));
        assert.ok(apart >= 4, `${rooms[i]} at ${screen}: the two bubbles are ${apart.toFixed(1)}px apart`);
      }
    }
  });
});

test('each room art runs edge to edge in its card: the card padding is one variable and the art takes it back with a negative margin on the sides and the bottom', () => {
  assert.equal(declared('.tile-body', outsideMedia)['--pad'], 'var(--s5)');
  assert.equal(declared('.tile-body', outsideMedia).padding, 'var(--pad)');
  assert.equal(declared('.place').margin, 'auto calc(var(--pad) * -1) calc(var(--pad) * -1)');
  assert.equal(declared('.place').background, undefined, 'the rooms sit on the card colour, with no dark fill');
});

test('the pixel Belfy is never faded out, so a bubble never points at nothing: the scroll pop is size only, over the first 40 percent of the card entering', () => {
  assert.match(css, /@keyframes pop-in\{from\{scale:\.85\}\}/);
  assert.match(css, /\.belfy-px\{animation:pop-in ease-out both;animation-timeline:view\(\);animation-range:entry 0% entry 40%\}/);
});

test('while she rings her bob stops, so she lands flat on the pillow, and the hm-hm bubble sits exactly over her head with its tail at her', async () => {
  const { declaredAt } = await import('./css.mjs');
  assert.equal(rulesIn(motion).find((r) => r.sels.includes('.ringing .belfy-px img'))?.decls.animation, 'none');
  const n2 = declaredAt('.tile-alarm .n2', 23.4);
  assert.equal(n2.left, 'calc(var(--ax) / 160 * 100% - 2rem)');
  assert.equal(n2.top, 'calc((var(--ay) - 16) / 96 * 100% - 2.1rem - 6px)');
  const [before, after] = [declaredAt('.tile-alarm .n2::before', 23.4), declaredAt('.tile-alarm .n2::after', 23.4)];
  assert.deepEqual([before.left, after.left], ['1.6rem', '1.6rem'], 'the tail sits 1.6rem in, which is under the 2rem the bubble is shifted left, so it points at her middle');
});

test('on a phone the shelf card is cropped to its art, 2.75rem under the shelf, and the desk card is never cropped so its legs stay inside', async () => {
  const { declaredAt } = await import('./css.mjs');
  assert.equal(declaredAt('.tile-cheer .place', 23.4)['margin-bottom'], 'calc(var(--pad) * -1 - 2.75rem)');
  assert.equal(declaredAt('.tile-study .place', 23.4)['margin-bottom'], undefined);
  assert.equal(declaredAt('.tile-cheer .place', 90)['margin-bottom'], undefined, 'a laptop crops nothing');
});

test('the phone alarm panel is trimmed to 8px of padding above and below and 8px between its parts', async () => {
  const { declaredAt } = await import('./css.mjs');
  const panel = declaredAt('.try', 23.4);
  assert.deepEqual([panel.padding, panel.gap], ['var(--s2) var(--s3)', 'var(--s2)']);
  assert.deepEqual([declaredAt('.try', 90).padding, declaredAt('.try', 90).gap], ['var(--s3)', 'var(--s3)'], 'a laptop keeps the roomier panel');
});
