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

test('ringing the alarm: the clock flashes pink once for 600 ms, the two bubbles pop once, 150 ms apart', () => {
  const clock = anim('.ringing .clock');
  assert.deepEqual([clock.name, clock.ms, clock.steps, clock.infinite], ['flash', 600, 'steps(1)', false]);
  const bubble = anim('.ringing .noise');
  assert.deepEqual([bubble.name, bubble.ms, bubble.steps, bubble.infinite, bubble.fill], ['bubble-pop', 450, 'steps(4)', false, 'backwards']);
  assert.equal(anim('.ringing .n2').delay, 150);
  const flash = keyframes('flash').find((f) => f.at.includes(0) && f.at.includes(60));
  assert.deepEqual([flash.decls.color, flash.decls.background], ['var(--ink)', 'var(--pink)']);
  assert.ok(keyframes('bubble-pop').some((f) => f.at.includes(0) && /scale/.test(Object.keys(f.decls).join())));
  assert.ok(!keyframes('flash').concat(keyframes('bubble-pop')).some((f) => f.decls.animation));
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
  assert.ok((body.match(/var\(--bevel\)/g) || []).length >= 5, 'raised things use var(--bevel)');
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

