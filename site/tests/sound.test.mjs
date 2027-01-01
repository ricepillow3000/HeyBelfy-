import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { createSound, table, wire } from '../sound.js';
import { declared } from './css.mjs';
import { ratio, resolve } from './colour.mjs';
import { blocks, outsideMedia } from './source.mjs';
import { Buf, FakeCtx, Gain, Osc, memory } from './fake-audio.mjs';


const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const src = read('sound.js');

const NAMES = ['tap', 'swoosh', 'pick', 'winbtn', 'hum', 'chime', 'boop'];
const rig = (stored) => {
  const mine = [];
  const Mine = class extends FakeCtx { constructor() { super(); mine.push(this); } };
  const store = memory(stored);
  const engine = createSound(Mine, store);
  return { engine, store, ctx: () => mine[0], made: mine };
};
const unlocked = (stored) => {
  const r = rig(stored);
  r.engine.unlock();
  r.base = r.ctx().nodes.length;
  return r;
};
const added = (r) => r.ctx().nodes.slice(r.base);
const isSource = (n) => n instanceof Osc;
const reaches = (n, goal, seen = new Set()) => n === goal || (!seen.has(n) && seen.add(n) && n.out.some((o) => reaches(o, goal, seen)));
const play = (r, name) => {
  r.base = r.ctx().nodes.length;
  r.engine[name]();
};

test('the engine makes these sounds, the ring of the phone (John 2026-12-30) and no others, so no sound is left behind by a piece that is gone', () => {
  assert.deepEqual(Object.keys(rig().engine).filter((k) => !['prepare', 'unlock', 'toggle', 'ring'].includes(k)).sort(), [...NAMES].sort());
});

test('nothing makes a sound before the first gesture', () => {
  const r = rig();
  for (const n of NAMES) r.engine[n]();
  assert.equal(r.made.length, 0, 'no AudioContext until unlock() runs on a real gesture');
  r.engine.unlock();
  r.engine.unlock();
  assert.equal(r.made.length, 1, 'unlock makes exactly one AudioContext');
  assert.ok(r.ctx().resumed >= 1, 'unlock resumes the context');
});

test('prepare does the slow work early: one context, the filter chain and the noise, no resume, and a later unlock only resumes', () => {
  const r = rig();
  r.engine.prepare();
  r.engine.prepare();
  assert.equal(r.made.length, 1, 'one AudioContext however often it is prepared');
  assert.equal(r.ctx().resumed, 0, 'preparing never resumes: that waits for a real press');
  const built = r.ctx().nodes.length;
  assert.ok(built >= 2, 'the master gain and the soft filter are built early');
  r.engine.tap();
  assert.equal(r.ctx().nodes.length, built, 'a suspended context plays nothing');
  r.engine.unlock();
  assert.equal(r.made.length, 1, 'unlock reuses the prepared context');
  assert.equal(r.ctx().nodes.length, built, 'and builds nothing, it only resumes');
  assert.ok(r.ctx().resumed >= 1);
});

for (const name of NAMES) {
  test(`${name}: builds nodes and schedules start and stop on the audio clock`, () => {
    const r = unlocked();
    play(r, name);
    const now = r.ctx().currentTime;
    const nodes = added(r);
    const sources = nodes.filter(isSource);
    assert.ok(sources.length >= 1, `${name} must create at least one oscillator or noise source`);
    for (const s of sources) {
      assert.equal(s.starts.length, 1, 'each source starts once');
      assert.equal(s.stops.length, 1, 'each source stops once');
      assert.ok(s.starts[0] >= now, 'start is on or after ctx.currentTime');
      assert.ok(s.stops[0] > s.starts[0], 'stop comes after start');
      assert.ok(s.stops[0] - now <= 1.2, 'every sound is short (1.2 s or less)');
      assert.ok(reaches(s, r.ctx().destination), 'every source is wired to the speakers');
    }
    for (const g of nodes.filter((n) => n instanceof Gain)) {
      assert.ok(g.gain.calls.length >= 2, 'every envelope is scheduled, not left flat');
      for (const [kind, v, t] of g.gain.calls) {
        assert.ok(v >= 0 && v <= 0.6, `${name}: gain ${v} stays soft`);
        if (kind !== 'value') assert.ok(t >= now, 'gain events are not scheduled in the past');
      }
    }
    for (const n of nodes) for (const p of [n.frequency, n.Q]) for (const [kind, v, t] of p?.calls ?? []) if (kind !== 'value') assert.ok(t >= now, 'param events are not in the past');
  });
}

test('the master volume is gentle and goes through a soft low-pass', () => {
  const r = unlocked();
  const master = r.ctx().nodes.find((n) => n instanceof Gain);
  const level = master.gain.calls.find((c) => c[0] === 'value')[1];
  assert.ok(level > 0 && level <= 0.25, 'master gain is 0.25 or lower');
  const soft = master.out[0];
  assert.equal(soft.type, 'lowpass', 'the master goes through a low-pass so nothing is harsh');
  const cutoff = soft.frequency.calls.find((c) => c[0] === 'value')[1];
  assert.ok(cutoff >= 2000 && cutoff <= 6000, `the low-pass cuts at ${cutoff} Hz: above 6000 the high chirps get through, below 2000 she sounds muffled`);
  assert.ok(soft.out.includes(r.ctx().destination));
});

test('mute silences everything, remembers the choice, and unmute plays a tap', () => {
  const r = unlocked();
  assert.equal(r.engine.toggle(), false, 'toggle returns whether sound is on');
  assert.equal(r.store.data['heybelfy-sound'], 'off');
  assert.equal(r.engine.muted, true);
  for (const n of NAMES) play(r, n);
  assert.equal(added(r).length, 0, 'muted: not one node is created');
  const master = r.ctx().nodes.find((n) => n instanceof Gain);
  assert.equal(master.gain.calls.at(-1)[1], 0, 'muted: master fades to 0 so tails stop');
  assert.equal(r.engine.toggle(), true);
  assert.equal(r.store.data['heybelfy-sound'], 'on');
  assert.ok(added(r).length > 0, 'turning sound back on plays a confirming tap');
  assert.ok(master.gain.calls.at(-1)[1] > 0);
});

test('a saved mute stays muted after a reload, before any gesture', () => {
  const r = rig('off');
  assert.equal(r.engine.muted, true);
  r.engine.unlock();
  r.base = r.ctx().nodes.length;
  r.engine.tap();
  assert.equal(added(r).length, 0);
  assert.equal(r.ctx().nodes.find((n) => n instanceof Gain).gain.calls.find((c) => c[0] === 'value')[1], 0, 'master starts at 0 when muted');
});

test('storage that throws never breaks the sounds', () => {
  const bad = { getItem() { throw new Error('blocked'); }, setItem() { throw new Error('blocked'); } };
  const engine = createSound(FakeCtx, bad);
  engine.unlock();
  assert.doesNotThrow(() => engine.toggle());
  assert.equal(engine.muted, true);
});

test('spam never stacks: a sound will not restart inside its gap', () => {
  const r = unlocked();
  r.engine.swoosh();
  const first = added(r).length;
  assert.ok(first > 0);
  r.engine.swoosh();
  r.ctx().currentTime += 0.01;
  r.engine.swoosh();
  assert.equal(added(r).length, first, 'two more swooshes inside the gap add nothing');
  r.ctx().currentTime += 2;
  r.engine.swoosh();
  assert.equal(added(r).length, first * 2, 'after the gap it plays again');
});

test('many different sounds in one second are capped', () => {
  const r = unlocked();
  let played = 0;
  for (const n of NAMES) {
    const before = r.ctx().nodes.length;
    play(r, n);
    if (r.ctx().nodes.length > before) played++;
  }
  assert.equal(played, NAMES.length, 'all seven fit');
  r.ctx().currentTime += 0.2;
  play(r, 'pick');
  assert.ok(added(r).length > 0, 'and so does the eighth, so the next one is the ninth');
  r.ctx().currentTime += 0.3;
  play(r, 'tap');
  assert.equal(added(r).length, 0, 'the ninth in the same second is dropped, though its own gap is over');
  r.ctx().currentTime += 1;
  play(r, 'tap');
  assert.ok(added(r).length > 0, 'and a second later there is room again');
});

test('window buttons sound on press, because a dragged window captures the pointer and moves the click to its bar', () => {
  assert.equal(table.find((r) => r[1] === '.window-bar i')[0], 'pointerdown');
});

const VOID = new Set(['meta', 'link', 'input', 'img', 'br']);
const parse = () => {
  const nodes = [];
  const stack = [];
  for (const [, close, tag, attrs, self] of html.matchAll(/<(\/?)([a-z][a-z0-9]*)([^>]*?)(\/?)>/gi)) {
    if (close) { const i = stack.findLastIndex((n) => n.tag === tag); if (i >= 0) stack.length = i; continue; }
    const node = {
      tag,
      classes: (attrs.match(/class="([^"]*)"/)?.[1] ?? '').split(/\s+/).filter(Boolean),
      attrs: Object.fromEntries([...attrs.matchAll(/([\w-]+)="([^"]*)"/g)].map((a) => [a[1], a[2]])),
      up: [...stack],
    };
    nodes.push(node);
    if (!self && !VOID.has(tag)) stack.push(node);
  }
  return nodes;
};
const one = (n, c) => {
  const [, tag, rest] = c.match(/^([a-z]*)((?:\.[\w-]+|\[[\w-]+(?:=[^\]]+)?\])*)$/);
  return (!tag || n.tag === tag) && [...rest.matchAll(/\.([\w-]+)|\[([\w-]+)(?:=([^\]]+))?\]/g)].every(([, cls, a, v]) => cls ? n.classes.includes(cls) : v === undefined ? a in n.attrs : n.attrs[a] === v);
};
const hits = (n, sel) => sel.split(',').some((part) => { const [last, ...ups] = part.trim().split(/\s+/).reverse(); return one(n, last) && ups.every((u) => n.up.some((a) => one(a, u))); });
const dom = parse();

test('every interactable element in index.html is wired to a sound, except the seals, which are silent (John 2026-12-24), and the alarm, where the phone rings by itself (John 2026-12-30)', () => {
  const touchable = ['a[href]', 'button', 'input', '.window-bar i'];
  const playsNothingHere = '.song,.win-logo,.belfy-px,.gif,.stick,.ring-btn,.alarm-phone';
  const missing = [];
  for (const n of dom) {
    if (n.up.some((a) => a.classes.includes('hp')) || hits(n, playsNothingHere)) continue;
    for (const sel of touchable) if (hits(n, sel) && !table.some(([, s]) => hits(n, s))) missing.push(`${sel}: <${n.tag} class="${n.classes.join(' ')}">`);
  }
  assert.deepEqual(missing, [], 'add a row for these in the table in sound.js');
  for (const sel of touchable) assert.ok(dom.some((n) => hits(n, sel)), `${sel} is not in the page any more: drop it from this list`);
});

test('every table row points at a real sound and a real DOM event', () => {
  assert.ok(table.length >= 12);
  for (const [ev, sel, name, args] of table) {
    assert.match(ev, /^(click|change|focusin|pointerdown|pointerup)$/);
    assert.ok(sel);
    assert.ok([...NAMES, 'toggle'].includes(name), `${name} is not a sound`);
    assert.ok(args === undefined || typeof args === 'function');
  }
  const used = new Set(table.map((r) => r[2]));
  for (const n of NAMES.filter((n) => !['chime', 'boop'].includes(n))) assert.ok(used.has(n), `${n} is never triggered by the page`);
});

const watchers = [];
class Watch {
  constructor(fn) { this.fn = fn; this.cut = false; watchers.push(this); }
  observe(el, opts) { this.el = el; this.opts = opts; }
  disconnect() { this.cut = true; }
}
const house = () => {
  const on = {};
  const calls = [];
  let muted = false;
  watchers.length = 0;
  const notes = [{ dataset: {} }, { dataset: {} }];
  const els = { '.speaker': { hidden: true, attrs: {}, setAttribute(k, v) { this.attrs[k] = v; } } };
  const doc = { addEventListener: (t, f, c) => (on[t] ??= []).push({ f, c }), removeEventListener: (t, f, c) => { on[t] = (on[t] ?? []).filter((l) => !(l.f === f && l.c === c)); }, querySelector: (s) => els[s], querySelectorAll: (s) => (s === '.form-note' ? notes : []) };
  const engine = { prepare: () => calls.push(['prepare']), unlock: () => calls.push(['unlock']), toggle: () => { muted = !muted; calls.push(['toggle']); }, ring() {}, get muted() { return muted; } };
  for (const n of NAMES) engine[n] = (...a) => calls.push([n, ...a]);
  wire(doc, engine, Watch);
  const fire = (t, e) => (on[t] ?? []).forEach(({ f }) => f(e));
  return { on, calls, els, notes, fire };
};
const hitEvent = (sel, extra = {}) => { const target = { closest: (s) => (s === sel || s.split(',').map((x) => x.trim()).includes(sel) ? target : null), checked: true }; return { target, button: 0, pointerType: 'mouse', clientX: 5, relatedTarget: null, ...extra }; };

test('wire: every table row fires its sound when its element is touched', () => {
  for (const [ev, sel, name] of table) {
    const heard = ['mouse', 'touch'].some((pointerType) => {
      const h = house();
      const e = hitEvent(sel, { pointerType, key: 'Enter' });
      h.fire(ev, e);
      return h.calls.some((c) => c[0] === name);
    });
    assert.ok(heard, `${ev} on ${sel} should play ${name}`);
  }
});

test('wire: the first pointer over anything, or a focus, prepares sound long before any press, then those listeners are gone', () => {
  for (const first of ['pointerover', 'focusin']) {
    const h = house();
    const prepares = () => h.calls.filter((c) => c[0] === 'prepare').length;
    assert.ok(h.on[first].some((l) => l.c === true), `${first} prepares in the capture phase`);
    h.fire(first, hitEvent('.px-seal', { pointerType: 'mouse' }));
    assert.equal(prepares(), 1, `${first} calls prepare`);
    for (const t of ['pointerover', 'focusin']) h.fire(t, hitEvent('.px-seal', { pointerType: 'mouse' }));
    assert.equal(prepares(), 1, 'one prepare is all it needs: the listeners come off after the first use');
    assert.ok(!h.calls.some((c) => c[0] === 'unlock'), 'and never unlocks: only a press does');
  }
});

test('wire: right-clicks, touch pick-ups and the window buttons do not double up', () => {
  const h = house();
  h.fire('pointerdown', hitEvent('.px-seal', { button: 2 }));
  h.fire('pointerdown', hitEvent('.float .window-bar', { pointerType: 'touch' }));
  const onButton = hitEvent('.float .window-bar');
  const real = onButton.target.closest;
  onButton.target.closest = (s) => (s === 'i' ? onButton.target : real(s));
  h.fire('pointerdown', onButton);
  assert.deepEqual(h.calls.filter((c) => !['unlock'].includes(c[0])), []);
});

test('wire: the speaker button shows on, flips, and keeps aria-pressed in step', () => {
  const h = house();
  assert.equal(h.els['.speaker'].hidden, false, 'the button shows once sound can work');
  assert.equal(h.els['.speaker'].attrs['aria-pressed'], 'true');
  h.fire('click', hitEvent('.speaker'));
  assert.equal(h.els['.speaker'].attrs['aria-pressed'], 'false');
  h.fire('click', hitEvent('.speaker'));
  assert.equal(h.els['.speaker'].attrs['aria-pressed'], 'true');
});

test('wire: the form chimes on success and boops on error, nothing while saving', () => {
  const h = house();
  for (const note of h.notes) {
    const w = watchers.find((x) => x.el === note);
    assert.ok(w, 'every form note is watched, the hero and the last band');
    assert.ok(w.opts.attributeFilter.includes('data-state'));
    h.calls.length = 0;
    for (const state of ['busy', 'ok', 'error', 'error']) { note.dataset.state = state; w.fn(); }
    assert.deepEqual(h.calls.filter((c) => ['chime', 'boop'].includes(c[0])).map((c) => c[0]), ['chime', 'boop', 'boop']);
  }
});

test('John 2026-12-27, "make the bottom bar exactly like this": the little sound dish is a real labelled switch on the bar, reachable by keyboard, last of the four icons and before the clock', () => {
  const bar = html.match(/<nav class="taskbar"[\s\S]*?<\/nav>/)[0];
  const [whole, btn] = bar.match(/(<button class="quick speaker"[^>]*>)<img src="img\/bar-dish\.svg" width="16" height="16" alt=""[^>]*><\/button>/) ?? [];
  assert.ok(btn, 'the dish is a button, and its picture stays quiet because the button has the name');
  assert.match(btn, /type="button"/);
  assert.match(btn, /aria-pressed="true"/);
  assert.match(btn, /aria-label="Sound effects"/);
  assert.match(btn, /\bhidden\b/, 'hidden until sound.js knows audio works');
  assert.doesNotMatch(btn, /tabindex="-/, 'keyboard reachable');
  const dish = readFileSync(new URL('../img/bar-dish.svg', import.meta.url), 'utf8');
  assert.deepEqual([...new Set(dish.match(/fill="[^"]*"/g))].sort(), ['#141C33', '#1C5FB8', '#2FA8E8', '#8FDCFF', '#9AA0AC', '#FFD766'].map((c) => `fill="${c}"`), 'a dark line round a blue dish, never a pale one lost on the white bar');
  assert.ok(bar.lastIndexOf('class="quick"') < bar.indexOf(whole) && bar.indexOf(whole) < bar.indexOf('class="tray-clock"'));
});

test('the page loads sound.js as a module', () => {
  assert.match(html, /<script type="module" src="sound\.js"><\/script>/);
});

test('you can see at a glance that the sound is off: a red line crosses the dish and the dish fades, and it is a big enough touch target', () => {
  const off = declared('.speaker[aria-pressed=false]').background;
  const line = off.match(/^linear-gradient\(to top right,#0000 calc\(50% - 1px\),(var\(--mute\)) 0 calc\(50% \+ 1px\),#0000 0\)/)?.[1];
  assert.ok(line, 'one hard line from corner to corner, no fade');
  assert.ok(ratio(resolve(line), resolve('#FFFFFF')) >= 3, 'the line stands out on the white bar');
  assert.ok(Number(declared('.speaker[aria-pressed=false] img').opacity) <= 0.5);
  assert.deepEqual([declared('.speaker').background, declared('.speaker img').opacity], [undefined, undefined], 'neither shows while sound is on');
  const phone = declared('.quick', outsideMedia);
  assert.ok(parseFloat(phone['min-width']) >= 2.75 && parseFloat(phone['min-height']) >= 2.75, '44px for a thumb');
  const mouse = declared('.quick', blocks(css, '@media (min-width:80rem) and (min-height:35rem)').join('\n'));
  assert.ok(parseFloat(mouse['min-width']) >= 1.5 && parseFloat(mouse['min-height']) >= 1.5, '24px for a mouse on the thin laptop bar');
});

test('sound.js follows the house rules', () => {
  assert.doesNotMatch(src, /\/\/|\/\*/, 'no comments');
  assert.doesNotMatch(src, /setTimeout|setInterval|requestAnimationFrame|Date\.now|performance\.now/, 'no timers: schedule on ctx.currentTime');
  assert.doesNotMatch(src, /—|–/, 'no em or en dashes');
  assert.doesNotMatch(src, /gradient|#[0-9A-Fa-f]{3,6}\b/);
  assert.doesNotMatch(src, /https?:|fetch\(|new Audio|<audio|import\s/, 'no downloads, no libraries');
  assert.match(src, /createOscillator/);
  assert.match(src, /createBuffer\(/, 'noise is built in code');
});

test('there are no audio files on the site', () => {
  const walk = (d) => readdirSync(new URL(`../${d}`, import.meta.url), { withFileTypes: true }).flatMap((e) => (e.isDirectory() && e.name !== 'node_modules' ? walk(`${d}${e.name}/`) : [`${d}${e.name}`]));
  assert.deepEqual(walk('').filter((f) => /\.(mp3|wav|ogg|m4a|aac|flac|opus)$/i.test(f)), []);
  for (const f of walk('gif/').filter((f) => /\.(webm|mp4)$/.test(f))) assert.doesNotMatch(readFileSync(new URL(`../${f}`, import.meta.url)).toString('latin1'), /A_OPUS|A_VORBIS|mp4a|soun/, `${f} is a silent video`);
  assert.doesNotMatch(html + read('app.js'), /<audio|new Audio\(/);
});

test('a plain phone scroll plays nothing: touch never sounds on pointerover, pointerdown or pointerup', () => {
  for (const [ev, sel, name] of table.filter((r) => ['pointerover', 'pointerdown', 'pointerup'].includes(r[0]))) {
    const h = house();
    h.fire(ev, hitEvent(sel, { pointerType: 'touch' }));
    h.fire('pointercancel', hitEvent(sel, { pointerType: 'touch' }));
    assert.deepEqual(h.calls.filter((c) => c[0] === name), [], `touch ${ev} on ${sel} must not play ${name}`);
  }
});

test('a touch tap sounds on click, so the window buttons answer a tap once', () => {
  for (const [sel, name] of [['.window-bar i', 'winbtn']]) {
    const h = house();
    h.fire('pointerdown', hitEvent(sel, { pointerType: 'touch' }));
    h.fire('click', hitEvent(sel, { pointerType: 'touch' }));
    assert.deepEqual(h.calls.filter((c) => c[0] === name).length, 1, `a tap on ${sel} plays ${name} once`);
    const m = house();
    m.fire('pointerdown', hitEvent(sel));
    m.fire('click', hitEvent(sel));
    assert.equal(m.calls.filter((c) => c[0] === name).length, 1, `a mouse press on ${sel} plays ${name} once, not twice`);
  }
});

test('the speaker button is really hidden until sound works', () => {
  assert.equal(declared('.quick').display, 'inline-flex');
  assert.equal(declared('.quick[hidden]').display, 'none', 'the display:inline-flex on .quick would override [hidden]');
});

test('blocked storage cannot take the sounds or the toggle away', async () => {
  const keep = ['localStorage', 'document', 'AudioContext', 'MutationObserver'].map((k) => [k, Object.getOwnPropertyDescriptor(globalThis, k)]);
  const pressed = {};
  const clicks = [];
  const button = { hidden: true, setAttribute(name, value) { pressed[name] = value; } };
  const els = { '.speaker': button };
  Object.defineProperty(globalThis, 'localStorage', { configurable: true, get() { throw new DOMException('denied', 'SecurityError'); } });
  globalThis.document = { querySelector: (q) => els[q], querySelectorAll: () => [], addEventListener: (type, fn) => type === 'click' && clicks.push(fn) };
  globalThis.AudioContext = FakeCtx;
  globalThis.MutationObserver = Watch;
  try {
    await import('../sound.js?blocked');
    assert.equal(button.hidden, false, 'the speaker still shows');
    assert.equal(pressed['aria-pressed'], 'true', 'sound defaults to on');
    for (const fn of clicks) fn(hitEvent('.speaker'));
    assert.equal(pressed['aria-pressed'], 'false', 'and the toggle still mutes');
  } finally {
    for (const [k, d] of keep) { if (d) Object.defineProperty(globalThis, k, d); else delete globalThis[k]; }
  }
});

test('a context that is not running plays nothing, and resuming does not burst', () => {
  const made = [];
  const engine = createSound(class extends FakeCtx { constructor() { super(); made.push(this); } resume() { this.resumed++; return Promise.resolve(); } }, memory());
  engine.unlock();
  const ctx = made[0];
  const base = ctx.nodes.length;
  for (const n of NAMES) engine[n]();
  assert.equal(ctx.nodes.length, base, 'suspended: nothing is queued');
  ctx.state = 'running';
  assert.equal(ctx.nodes.length, base, 'resuming does not release a burst');
  engine.tap();
  assert.ok(ctx.nodes.length > base, 'running again: sounds work');
});

test('the fake refuses what Chromium refuses: an exponential ramp to zero', () => {
  const r = unlocked();
  const g = r.ctx().createGain();
  assert.throws(() => g.gain.exponentialRampToValueAtTime(0, 1), RangeError);
  assert.throws(() => r.ctx().createOscillator().frequency.exponentialRampToValueAtTime(0, 1), RangeError);
});

const offsets = (name) => {
  const r = unlocked();
  r.engine[name]();
  const starts = added(r).filter(isSource).map((n) => n.starts[0]);
  const first = Math.min(...starts);
  return starts.map((x) => Math.round((x - first) * 1000));
};

test('multi-part sounds start their parts at the right moments', () => {
  assert.deepEqual(offsets('hum'), [0, 0], 'one hmm');
  assert.deepEqual(offsets('chime'), [0, 130, 130]);
  assert.deepEqual(offsets('winbtn'), [0, 50]);
});

test('every noise source starts inside its buffer', () => {
  for (const name of NAMES) {
    const r = unlocked();
    play(r, name);
    for (const s of added(r).filter((n) => n instanceof Buf)) {
      assert.ok(s.offsets[0] >= 0 && s.offsets[0] < s.buffer.duration, `${name}: noise start offset ${s.offsets[0]} must be inside the ${s.buffer.duration} s buffer`);
    }
  }
});

test('John 2026-12-23: the time machine took over from the toy phone, and it hums on a mouse click and on a tap, and never answer with the plain tap sound', () => {
  for (const pointerType of ['mouse', 'touch']) {
    const h = house();
    h.fire('click', hitEvent('.time-machine', { pointerType }));
    assert.equal(h.calls.filter((c) => c[0] === 'hum').length, 1, `${pointerType} click hums once`);
    assert.equal(h.calls.filter((c) => c[0] === 'tap').length, 0, `${pointerType} click is not a plain tap`);
  }
});

test('every sound keeps a gap: a second call 10 ms later adds nothing, and two seconds later it plays again', () => {
  for (const name of NAMES) {
    const r = unlocked();
    play(r, name);
    const first = added(r).length;
    assert.ok(first > 0, `${name} makes a sound`);
    r.ctx().currentTime += 0.01;
    r.engine[name]();
    assert.equal(added(r).length, first, `${name} does not stack inside its gap`);
    r.ctx().currentTime += 2;
    r.base = r.ctx().nodes.length - first;
    r.engine[name]();
    assert.ok(added(r).length > first, `${name} plays again after the gap`);
  }
});

