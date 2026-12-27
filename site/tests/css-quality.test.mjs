import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, motion, outsideMedia, blocks, still } from './source.mjs';
import { declared, anim, keyframes, rulesIn } from './css.mjs';

const num = (v) => parseFloat(String(v).match(/-?[\d.]+/)[0]);

test('hopping seals and icons: one 450 ms stepped hop that nudges 0.6rem up, motion only', () => {
  const hop = anim('.hop');
  assert.deepEqual([hop.name, hop.ms, hop.steps, hop.infinite], ['hop', 450, 'steps(4,start)', false]);
  assert.equal(declared('.live.react', motion).animation, undefined, 'one hop rule for every seal, no second one for the switch seal');
  const peak = keyframes('hop').find((f) => f.at.includes(40));
  assert.equal(num(peak.decls.translate.split(' ')[1]), -0.6);
  assert.ok(!rulesIn(still.replace(motion, '')).some((r) => r.sels.some((s) => /\.hop\b/.test(s))), 'nothing moves without motion');
});

test('John 2026-12-23: ringing the alarm flashes the clock pink once for 600 ms, beeps the waves twice, lights the bedroom photo like dawn and brings Belfy out from behind the door, all once, then back to how it was', () => {
  const clock = anim('.ringing .clock');
  assert.deepEqual([clock.name, clock.ms, clock.steps, clock.infinite], ['flash', 600, 'steps(1)', false]);
  const flash = keyframes('flash').find((f) => f.at.includes(0) && f.at.includes(60));
  assert.deepEqual(flash.decls, { '--face': 'var(--pink)' }, 'the paint inside his box turns pink, his pen lines stay (John 2026-12-27)');
  assert.match(declared('.clock::before').background, /^var\(--face,/, 'and his box is painted with that colour');
  const waves = anim('.ringing .waves');
  assert.deepEqual([waves.name, waves.ms, waves.infinite], ['beep', 300, false]);
  assert.match(declared('.ringing .waves', motion).animation, / 2$/);
  const room = anim('.ringing .room');
  assert.deepEqual([room.name, room.ms, room.infinite], ['dawn', 3600, false]);
  const belfy = anim('.ringing .belfy-px');
  assert.deepEqual([belfy.name, belfy.ms, belfy.infinite, belfy.fill], ['wake', 3600, false, undefined]);
  assert.match(declared('.tile-alarm .belfy-px:not(:focus-visible)')['clip-path'], /^inset/, 'she hides behind the door frame');
  assert.equal(keyframes('wake').find((f) => f.at.includes(22)).decls['clip-path'], 'inset(-200%)', 'and shows whole while it rings');
  const dawn = keyframes('dawn');
  assert.equal(dawn.find((f) => f.at.includes(0) && f.at.includes(100)).decls.filter, 'none');
  assert.ok(num(dawn.find((f) => f.at.includes(30)).decls.filter) > 1, 'brighter in the middle');
  assert.ok(!keyframes('flash').concat(dawn).some((f) => f.decls.animation));
});

test('John 2026-12-23: with reduced motion the bedroom photo stays bright and Belfy is simply out from behind the door, nothing moves', () => {
  const calm = blocks(css, '@media (prefers-reduced-motion:reduce)').join('\n');
  const woke = declared('.woke .room', calm);
  assert.ok(num(woke.filter) > 1, 'brighter than the plain photo');
  const out = declared('.tile-alarm .woke .belfy-px', calm);
  assert.equal(out['clip-path'], 'none');
  assert.match(out['--dx-act'], /--px/);
  assert.match(out['--lift'], /--py/);
  assert.deepEqual([woke.animation, out.animation], [undefined, undefined]);
});

test('a media query never repeats what the plain rule already says', () => {
  const base = rulesIn(outsideMedia);
  const repeats = [];
  for (const head of [...new Set(css.match(/@media[^{]*/g))]) {
    for (const inner of blocks(css, head)) {
      for (const r of rulesIn(inner)) {
        for (const sel of r.sels) {
          const plain = Object.assign({}, ...base.filter((b) => b.sels.includes(sel)).map((b) => b.decls));
          for (const [k, v] of Object.entries(r.decls)) if (plain[k] === v) repeats.push(`${head} ${sel}{${k}:${v}}`);
        }
      }
    }
  }
  assert.deepEqual(repeats, []);
});

test('the Win98 raised edge is one custom property and the sunk edge another, written once and used everywhere', () => {
  const root = declared(':root');
  assert.match(root['--bevel'], /^inset -1px -1px .*inset 1px 1px .*inset -2px -2px .*inset 2px 2px /, 'raised edge, four layers');
  assert.match(root['--bevel-in'], /^inset 1px 1px .*inset -1px -1px .*inset 2px 2px .*inset -2px -2px /, 'sunk edge, four layers');
  const body = css.replace(/:root\{[^}]*\}/, '');
  assert.doesNotMatch(body, /inset -1px -1px var|inset 1px 1px var/, 'no hand written edge outside the two properties');
  assert.ok((body.match(/var\(--bevel\)/g) || []).length >= 4, 'raised things use var(--bevel)');
  assert.ok((body.match(/var\(--bevel-in\)/g) || []).length >= 4, 'sunk things use var(--bevel-in)');
});

test('every piece that starts hidden in the html still hides when its css gives it a display, and nothing opens on its own', () => {
  const starts = [...html.matchAll(/<[a-z0-9]+\b[^>]*\shidden(?=[\s>])[^>]*>/g)].map((m) => m[0]);
  assert.ok(starts.length >= 4, `${starts.length} hidden pieces looked at`);
  let checked = 0;
  for (const tag of starts) {
    const classes = (tag.match(/class="([^"]*)"/)?.[1] ?? '').split(/\s+/).filter(Boolean);
    const sets = classes.filter((cls) => rulesIn().some((r) => r.sels.some((s) => s.trim().split(/\s+/).at(-1) === `.${cls}`) && r.decls.display && r.decls.display !== 'none'));
    if (!sets.length) continue;
    checked++;
    assert.ok(classes.some((cls) => rulesIn().some((r) => r.sels.includes(`.${cls}[hidden]`) && r.decls.display === 'none')), `${tag.slice(0, 60)} gets a display from .${sets[0]}, so it needs a [hidden]{display:none} rule or it shows when the page loads`);
  }
  assert.ok(checked >= 1, `${checked} hidden pieces that set a display were looked at`);
  assert.doesNotMatch(html, /<details\b[^>]*\sopen\b/, 'every expander starts closed');
});

test('the start menu items are spaced apart so a thumb never lands on two', () => {
  assert.ok(parseFloat(declared('.start-menu ul').gap) >= 0.4, 'at least .4rem between items');
  assert.ok(parseFloat(declared('.bevel')['min-height']) >= 2.75, 'and each item is a full 44px tall bevel');
});

test('a descendant rule never says again what the plain rule for the same thing already says, so a repeated join rule is dead weight', () => {
  const plain = rulesIn(outsideMedia).filter((r) => r.sels.every((s) => !/[\s>+~]/.test(s)));
  const said = [];
  for (const r of rulesIn(outsideMedia)) {
    for (const sel of r.sels) {
      const parts = sel.split(/\s+/);
      if (parts.length < 2) continue;
      const base = Object.assign({}, ...plain.filter((p) => p.sels.includes(parts.at(-1))).map((p) => p.decls));
      const entries = Object.entries(r.decls);
      if (entries.length && entries.every(([k, v]) => base[k] === v)) said.push(`${sel}{${entries.map((e) => e.join(':')).join(';')}}`);
    }
  }
  assert.deepEqual(said, []);
});

