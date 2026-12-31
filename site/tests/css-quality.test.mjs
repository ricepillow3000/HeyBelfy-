import { test } from 'node:test';
import assert from 'node:assert/strict';
import { css, html, motion, outsideMedia, offDesk, blocks, still } from './source.mjs';
import { declared, anim, keyframes, rulesIn } from './css.mjs';
import { at, moves, parts } from './alarm-room.mjs';

const num = (v) => parseFloat(String(v).match(/-?[\d.]+/)[0]);

test('hopping seals and icons: one 450 ms stepped hop that nudges 0.6rem up, motion only', () => {
  const hop = anim('.hop');
  assert.deepEqual([hop.name, hop.ms, hop.steps, hop.infinite], ['hop', 450, 'steps(4,start)', false]);
  assert.equal(declared('.live.react', motion).animation, undefined, 'one hop rule for every seal, no second one for the switch seal');
  const peak = keyframes('hop').find((f) => f.at.includes(40));
  assert.equal(num(peak.decls.translate.split(' ')[1]), -0.6);
  assert.ok(!rulesIn(still.replace(motion, '')).some((r) => r.sels.some((s) => /\.hop\b/.test(s))), 'nothing moves without motion');
});

test('John 2026-12-30: ringing the alarm flashes the 7:00 pink, shakes his phone and beeps the waves in one calm beat of 800 ms that goes on until she is found', () => {
  const now = at(1440, { alarm: 'ringing' });
  const beat = Object.fromEntries(parts.flatMap((n) => moves(n, now)).filter((m) => m.name !== 'bob').map((m) => [m.name, [m.ms, m.endless]]));
  assert.deepEqual(beat, { beep: [800, true], shake: [800, true], flash: [800, true] });
  const flash = keyframes('flash').find((f) => f.at.includes(0) && f.at.includes(60));
  assert.deepEqual(flash.decls, { '--face': 'var(--pink)' }, 'the paint inside his box turns pink, his pen lines stay (John 2026-12-27)');
  assert.match(declared('.clock::before').background, /^var\(--face,/, 'and his box is painted with that colour');
  assert.ok(!['flash', 'shake', 'beep'].flatMap((name) => keyframes(name)).some((f) => f.decls.animation));
  for (const name of ['flash', 'shake', 'beep']) assert.ok(keyframes(name).length > 0, `${name} is drawn`);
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
  assert.doesNotMatch(body.replace('.tray{display:flex;align-items:center;gap:.5rem;height:1.5rem;margin-left:auto;padding:0 .5rem 0 .25rem;box-shadow:inset 1px 1px var(--bar-line)}', ''), /inset -1px -1px var|inset 1px 1px var/, 'no hand written edge outside the two properties, only the thin line of the tray');
  assert.ok((body.match(/var\(--bevel\)/g) || []).length >= 4, 'raised things use var(--bevel)');
  assert.ok((body.match(/var\(--bevel-in\)/g) || []).length >= 4, 'sunk things use var(--bevel-in)');
});

test('every piece that starts hidden in the html still hides when its css gives it a display, and nothing opens on its own (John 2026-12-27: the start menu slides, so it hides with visibility, which also keeps it from taps and Tab)', () => {
  const starts = [...html.matchAll(/<[a-z0-9]+\b[^>]*\shidden(?=[\s>])[^>]*>/g)].map((m) => m[0]);
  assert.ok(starts.length >= 4, `${starts.length} hidden pieces looked at`);
  let checked = 0;
  for (const tag of starts) {
    const classes = (tag.match(/class="([^"]*)"/)?.[1] ?? '').split(/\s+/).filter(Boolean);
    const sets = classes.filter((cls) => rulesIn().some((r) => r.sels.some((s) => s.trim().split(/\s+/).at(-1) === `.${cls}`) && r.decls.display && r.decls.display !== 'none'));
    if (!sets.length) continue;
    checked++;
    const shut = Object.assign({}, ...classes.map((cls) => declared(`.${cls}[hidden]`, outsideMedia)));
    const slides = classes.includes('start-menu');
    assert.equal(slides ? shut.visibility : shut.display, slides ? 'hidden' : 'none', `${tag.slice(0, 60)} gets a display from .${sets[0]}, so it needs a [hidden] rule that puts it away or it shows when the page loads`);
    for (const cls of classes) for (const r of rulesIn()) if (r.sels.includes(`.${cls}[hidden]`)) assert.doesNotMatch(r.decls.visibility ?? 'hidden', /visible/, `.${cls}[hidden] stays away at every size`);
  }
  assert.ok(checked >= 1, `${checked} hidden pieces that set a display were looked at`);
  assert.doesNotMatch(html, /<details\b[^>]*\sopen\b/, 'every expander starts closed');
});

test('John 2026-12-27, "make it look exactly like that": the start menu rows touch like real Win98, so for a thumb each row is a full 44px tall and no row ever overlaps the next', () => {
  assert.equal(declared('.start-menu a', offDesk)['min-height'], '2.75rem');
  for (const sel of ['.start-menu a', '.start-menu li', '.start-menu ul', '.start-menu .task']) for (const r of rulesIn().filter((x) => x.sels.includes(sel))) {
    assert.doesNotMatch(`${r.decls.margin ?? ''} ${r.decls['margin-top'] ?? ''} ${r.decls['margin-bottom'] ?? ''}`, /-/, `${sel} never slides over its neighbour`);
    for (const k of ['height', 'max-height', 'grid-auto-rows', 'position', 'translate', 'transform']) assert.equal(r.decls[k], undefined, `${sel} ${k}`);
  }
  assert.deepEqual(declared('.start-menu .etched'), { 'margin-top': '3px', 'padding-top': '4px', 'border-top': '1px solid var(--low)', 'box-shadow': 'inset 0 1px var(--etch)' }, 'only the two cut lines add room');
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

