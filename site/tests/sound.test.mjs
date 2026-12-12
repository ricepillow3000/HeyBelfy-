import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { createSound, table, wire } from '../sound.js';
import { declared } from './css.mjs';
import { Buf, FakeCtx, Filter, Gain, Osc, memory } from './fake-audio.mjs';
import { boot } from './boot.mjs';


const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8').replace(/\r\n/g, '\n');
const html = read('index.html');
const css = read('style.css');
const src = read('sound.js');

const NAMES = ['tap', 'swoosh', 'pick', 'winbtn', 'pop', 'wave', 'pout', 'ring', 'hum', 'chime', 'boop', 'rustle', 'clank', 'squish', 'boing', 'squeak', 'tug', 'rip', 'carry', 'retape', 'whoosh', 'yodel', 'jingle', 'call'];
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
const sig = (r) => JSON.stringify(added(r).map((n) => [n.constructor.name, n.type, n.starts?.length, (n.frequency?.calls ?? []).map((c) => [c[0], c[1]]), (n.gain?.calls ?? []).map((c) => [c[0], c[1]])]));
const play = (r, name, arg) => {
  r.base = r.ctx().nodes.length;
  r.engine[name](arg);
};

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
    play(r, name, name === 'boing' ? 1 : undefined);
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
  assert.ok(played > 0 && played <= 8, `at most 8 sounds start per second, got ${played}`);
});

test('Belfy: the pop waits for the first gesture, then plays on the first wave', () => {
  const a = unlocked();
  a.engine.pop();
  const direct = sig(a);
  const b = rig();
  b.engine.pop();
  assert.equal(b.made.length, 0, 'pop before a gesture makes no context');
  b.engine.unlock();
  b.base = b.ctx().nodes.length;
  b.engine.wave();
  assert.equal(sig(b), direct, 'the owed pop plays instead of the first wave');
  b.ctx().currentTime += 5;
  b.base = b.ctx().nodes.length;
  b.engine.wave();
  assert.notEqual(sig(b), direct, 'the next wave is the wave melody');
});

test('Belfy: waving at her before the first gesture does not use up the owed pop', () => {
  const a = unlocked();
  a.engine.pop();
  const direct = sig(a);
  const b = rig();
  b.engine.pop();
  b.engine.wave();
  b.engine.unlock();
  b.base = b.ctx().nodes.length;
  b.engine.wave();
  assert.equal(sig(b), direct, 'the first wave after the gesture is still the pop');
});

test('window buttons sound on press, because a dragged window captures the pointer and moves the click to its bar', () => {
  assert.equal(table.find((r) => r[1] === '.window-bar i')[0], 'pointerdown');
});

test('clipping sounds are four different sounds, and the tug leans with the side', () => {
  const r = unlocked();
  const sigs = [];
  for (const n of ['tug', 'rip', 'carry', 'retape']) { play(r, n); sigs.push(sig(r)); r.ctx().currentTime += 3; }
  assert.equal(new Set(sigs).size, 4, 'tug, rip, carry and retape are four different sounds');
  const retapeSources = (() => { const q = unlocked(); q.engine.retape(); return added(q).filter(isSource).length; })();
  assert.ok(retapeSources >= 2, 'retape is a stretch plus a press thup');
  const creak = (side) => { const q = unlocked(); q.engine.tug(side); return added(q).find((n) => n.constructor === Osc).frequency.calls[0][1]; };
  assert.ok(creak(1) > creak(-1), 'tugging right creaks higher than tugging left');
});

test('app.js reaches the engine through one global that sound.js sets', () => {
  assert.match(src, /globalThis\.belfySound = engine/);
  assert.doesNotMatch(src, /export const \{/, 'no unused exports');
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

test('every interactable element in index.html is wired to a sound', () => {
  const touchable = ['a[href]', 'button', 'input', '.window-bar i', '.win-logo'];
  const missing = [];
  for (const n of dom) {
    if (n.up.some((a) => a.classes.includes('hp'))) continue;
    for (const sel of touchable) if (hits(n, sel) && !table.some(([, s]) => hits(n, s))) missing.push(`${sel}: <${n.tag} class="${n.classes.join(' ')}">`);
  }
  assert.deepEqual(missing, [], 'add a row for these in the table in sound.js');
  for (const sel of touchable) assert.ok(dom.some((n) => hits(n, sel)), `${sel} is not in the page any more: drop it from this list`);
});

test('every table row points at a real sound and a real DOM event', () => {
  assert.ok(table.length >= 15);
  for (const [ev, sel, name, args] of table) {
    assert.match(ev, /^(click|change|focusin|pointerdown|pointerup|pointerover|belfy-press|belfy-let-go)$/);
    assert.ok(sel);
    assert.ok([...NAMES, 'toggle'].includes(name), `${name} is not a sound`);
    assert.ok(args === undefined || typeof args === 'function');
  }
  const used = new Set(table.map((r) => r[2]));
  for (const n of NAMES.filter((n) => !['tug', 'rip', 'carry', 'retape', 'pop', 'chime', 'boop', 'yodel', 'jingle'].includes(n))) assert.ok(used.has(n), `${n} is never triggered by the page`);
});

test('the desk toys and the pixel seals each have a tap sound', () => {
  assert.ok(table.some(([ev, s]) => ev === 'click' && s === '.stick'));
  for (const toy of ['.toy-folder', '.toy-trash', '.toy-phone', '.toy-ball', '.px-seal']) assert.ok(table.some(([ev, s]) => ev === 'click' && s === toy), `${toy} has a sound`);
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
  const els = { '.speaker': { hidden: true, attrs: {}, setAttribute(k, v) { this.attrs[k] = v; } }, '.win-logo': { classList: { has: false, contains() { return this.has; } } }, '.mountain': { classList: { contains: () => false } } };
  const doc = { addEventListener: (t, f, c) => (on[t] ??= []).push({ f, c }), removeEventListener: (t, f, c) => { on[t] = (on[t] ?? []).filter((l) => !(l.f === f && l.c === c)); }, querySelector: (s) => els[s], querySelectorAll: (s) => (s === '.form-note' ? notes : []) };
  const engine = { prepare: () => calls.push(['prepare']), unlock: () => calls.push(['unlock']), toggle: () => { muted = !muted; calls.push(['toggle']); }, get muted() { return muted; } };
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
      e.target.moved = true;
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
    h.fire(first, hitEvent('.toy-folder', { pointerType: 'mouse' }));
    assert.equal(prepares(), 1, `${first} calls prepare`);
    for (const t of ['pointerover', 'focusin']) h.fire(t, hitEvent('.toy-folder', { pointerType: 'mouse' }));
    assert.equal(prepares(), 1, 'one prepare is all it needs: the listeners come off after the first use');
    assert.ok(!h.calls.some((c) => c[0] === 'unlock'), 'and never unlocks: only a press does');
  }
});

test('wire: right-clicks, touch pick-ups and the window buttons do not double up', () => {
  const h = house();
  h.fire('pointerdown', hitEvent('.toy-ball', { button: 2 }));
  h.fire('pointerdown', hitEvent('.float .window-bar', { pointerType: 'touch' }));
  const onButton = hitEvent('.float .window-bar');
  const real = onButton.target.closest;
  onButton.target.closest = (s) => (s === 'i' ? onButton.target : real(s));
  h.fire('pointerdown', onButton);
  assert.deepEqual(h.calls.filter((c) => !['unlock'].includes(c[0])), []);
});

test('wire: Belfy waves only when the pointer comes in from outside her window', () => {
  const h = house();
  h.fire('pointerover', hitEvent('.win-logo', { relatedTarget: { closest: (s) => (s === '.win-logo' ? {} : null) } }));
  assert.equal(h.calls.filter((c) => c[0] === 'wave').length, 0);
  h.fire('pointerover', hitEvent('.win-logo'));
  assert.equal(h.calls.filter((c) => c[0] === 'wave').length, 1);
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

test('wire: Belfy pops once when her Rive window turns on', () => {
  const h = house();
  const w = watchers.find((x) => x.el === h.els['.win-logo']);
  assert.ok(w, 'the hero window is watched');
  w.fn(null, w);
  assert.equal(h.calls.filter((c) => c[0] === 'pop').length, 0, 'not before she is on');
  h.els['.win-logo'].classList.has = true;
  w.fn(null, w);
  assert.equal(h.calls.filter((c) => c[0] === 'pop').length, 1);
  assert.ok(w.cut, 'it stops watching after the first pop');
});

test('the speaker toggle is a real labelled button in the tray, reachable by keyboard', () => {
  const tray = html.match(/<span class="tray">[\s\S]*?<\/span>\s*<\/nav>/)?.[0] ?? '';
  const btn = tray.match(/<button[^>]*class="bevel speaker"[^>]*>/)?.[0] ?? tray.match(/<button[^>]*>/)?.[0];
  assert.ok(btn, 'add <button class="speaker"> inside .tray');
  assert.match(btn, /class="bevel speaker"/);
  assert.match(btn, /type="button"/);
  assert.match(btn, /aria-pressed="true"/);
  assert.match(btn, /aria-label="[^"]+"/);
  assert.match(btn, /\bhidden\b/, 'hidden until sound.js knows audio works');
  assert.doesNotMatch(btn, /tabindex="-/, 'keyboard reachable');
  assert.match(tray, /class="tray-clock"/, 'the clock stays next to it');
  assert.ok(tray.indexOf('class="speaker"') < tray.indexOf('class="tray-clock"'));
  const art = tray.match(/<button[\s\S]*?<\/button>/)[0];
  assert.deepEqual([...new Set(art.match(/#[0-9A-Fa-f]{6}/g))].filter((h) => !['#141C33', '#25335C', '#6086F2', '#9FABCF', '#FF9DB8', '#FFFFFF'].includes(h.toUpperCase())), [], 'pixel icon uses only the palette');
  assert.match(art, /<svg[^>]*aria-hidden="true"/);
});

test('the page loads sound.js as a module', () => {
  assert.match(html, /<script type="module" src="sound\.js"><\/script>/);
});

test('the speaker button has its own look and a big enough touch target', () => {
  assert.match(css, /\.speaker\s*\{[^}]*(width|min-width):\s*2\.75rem/);
  assert.match(css, /\.speaker \.off,\.speaker\[aria-pressed=false\] \.on\{display:none\}/, 'the waves hide when off, the cross hides when on');
  assert.match(css, /\.speaker\[aria-pressed=false\] \.off\{display:inline\}/, 'the cross shows when off');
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
  assert.deepEqual(walk('').filter((f) => /\.(mp3|wav|ogg|m4a|aac|flac|opus|webm)$/i.test(f)), []);
  assert.doesNotMatch(html + read('app.js'), /<audio|new Audio\(/);
});

test('a plain phone scroll plays nothing: touch never sounds on pointerover, pointerdown or pointerup', () => {
  assert.equal(declared('.mountain')['touch-action'], 'none', 'the mountain is a piece a finger does not scroll with, so it may answer a touch press');
  for (const [ev, sel, name] of table.filter((r) => ['pointerover', 'pointerdown', 'pointerup'].includes(r[0]) && r[1] !== '.mountain')) {
    const h = house();
    h.fire(ev, hitEvent(sel, { pointerType: 'touch' }));
    h.fire('pointercancel', hitEvent(sel, { pointerType: 'touch' }));
    assert.deepEqual(h.calls.filter((c) => c[0] === name), [], `touch ${ev} on ${sel} must not play ${name}`);
  }
});

test('a touch tap sounds on click, so Belfy and the toys answer a tap once', () => {
  for (const [sel, name] of [['.win-logo', 'pout'], ['.window-bar i', 'winbtn']]) {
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

test('Belfy only waves at a mouse', () => {
  const h = house();
  h.fire('pointerover', hitEvent('.win-logo', { pointerType: 'touch' }));
  h.fire('pointerover', hitEvent('.win-logo', { pointerType: 'pen' }));
  assert.equal(h.calls.filter((c) => c[0] === 'wave').length, 0);
});

test('the speaker button is really hidden until sound works', () => {
  assert.match(css, /\.speaker\[hidden\]\s*\{\s*display:\s*none/, 'the display:flex on .speaker would override [hidden]');
});

test('blocked storage cannot take the sounds or the toggle away', async () => {
  const keep = ['localStorage', 'document', 'AudioContext', 'MutationObserver', 'belfySound'].map((k) => [k, Object.getOwnPropertyDescriptor(globalThis, k)]);
  const button = { hidden: true, setAttribute() {} };
  const els = { '.speaker': button, '.win-logo': { classList: { contains: () => false } }, '.mountain': { classList: { contains: () => false } } };
  Object.defineProperty(globalThis, 'localStorage', { configurable: true, get() { throw new DOMException('denied', 'SecurityError'); } });
  globalThis.document = { querySelector: (q) => els[q], querySelectorAll: () => [], addEventListener() {} };
  globalThis.AudioContext = FakeCtx;
  globalThis.MutationObserver = Watch;
  try {
    await import('../sound.js?blocked');
    assert.equal(typeof globalThis.belfySound?.hum, 'function', 'the engine is still there');
    assert.equal(button.hidden, false, 'the speaker still shows');
    globalThis.belfySound.unlock();
    assert.equal(globalThis.belfySound.muted, false, 'sound defaults to on');
    assert.equal(globalThis.belfySound.toggle(), false, 'and the toggle still mutes');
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

const offsets = (name, arg) => {
  const r = unlocked();
  r.engine[name](arg);
  const starts = added(r).filter(isSource).map((n) => n.starts[0]);
  const first = Math.min(...starts);
  return starts.map((x) => Math.round((x - first) * 1000));
};

test('multi-part sounds start their parts at the right moments', () => {
  assert.deepEqual(offsets('pop'), [0, 0], 'one rising hum, a fundamental and its octave');
  assert.deepEqual(offsets('wave'), [0, 0, 200, 200], 'hm-hm');
  assert.deepEqual(offsets('call'), [0, 0, 220, 220, 440, 440], 'hm, hm, hmmm');
  assert.deepEqual(offsets('chime'), [0, 130, 130]);
  assert.deepEqual(offsets('retape'), [0, 200]);
  assert.deepEqual(offsets('winbtn'), [0, 50]);
  assert.deepEqual(offsets('ring'), [0, 80, 220, 300]);
  assert.deepEqual(offsets('pout'), [0, 0], 'one long low hum');
});

const sourceOf = (name, arg, pick) => {
  const r = unlocked();
  r.engine[name](arg);
  return added(r).filter(isSource).find(pick);
};

test('a tear brightens: the rip filter sweeps up from about 1200 to 4500 Hz while the level climbs, then cuts sharply', () => {
  const r = unlocked();
  r.engine.rip();
  const [filter] = added(r).filter((n) => n instanceof Filter);
  const [start, ramp] = [filter.frequency.calls.find((c) => c[0] === 'set'), filter.frequency.calls.find((c) => c[0] === 'exp')];
  assert.ok(start[1] >= 1000 && start[1] <= 1400, `starts near 1200 Hz, got ${start[1]}`);
  assert.ok(ramp[1] >= 4000 && ramp[1] <= 5000, `ends near 4500 Hz, got ${ramp[1]}`);
  const gain = added(r).find((n) => n instanceof Gain);
  const peaks = gain.gain.calls.filter((c) => c[0] === 'lin' && c[1] > 0).map((c) => c[1]);
  assert.ok(peaks.at(-1) > peaks[0] * 1.8, 'the last pull of the tear is much louder than the first');
  assert.equal(Math.max(...peaks), peaks.at(-1), 'the loudest bit is the end');
  const [fall] = gain.gain.calls.slice(-1);
  assert.equal(fall[1], 0, 'it ends on a hard cut');
});

test('the ball wobbles like a spring: a 10 to 14 Hz pitch wobble that fades over half a second', () => {
  const osc = sourceOf('boing', 1, (n) => n.constructor === Osc);
  const pts = osc.frequency.calls.filter((c) => c[0] === 'exp' || c[0] === 'set');
  const times = pts.map((c) => c[2] - pts[0][2]);
  const turns = pts.slice(2).map((c, i) => Math.sign(c[1] - pts[i + 1][1]));
  const flips = turns.filter((d, i) => i && d !== turns[i - 1]).length;
  assert.ok(flips >= 6, `the pitch goes up and down several times, got ${flips}`);
  const gaps = times.slice(3).map((t, i) => t - times[i + 2]);
  const half = gaps.reduce((a, b) => a + b) / gaps.length;
  assert.ok(1 / (2 * half) >= 10 && 1 / (2 * half) <= 14, `wobble rate ${(1 / (2 * half)).toFixed(1)} Hz is between 10 and 14`);
  assert.ok(times.at(-1) >= 0.45 && times.at(-1) <= 0.6, 'the wobble lasts about half a second');
  const swing = (i) => Math.abs(pts[i][1] - pts[i - 1][1]);
  assert.ok(swing(pts.length - 1) < swing(3) / 2, 'and it dies away');
});

test('the tin can clank is gentler: its first partial is 0.25 and the three ringing partials stay under 0.8', () => {
  const r = unlocked();
  r.engine.clank();
  const peaks = added(r).filter((n) => n instanceof Gain).slice(0, 3).map((g) => g.gain.calls.find((c) => c[0] === 'lin')[1]);
  assert.equal(peaks[0], 0.25);
  assert.ok(peaks.reduce((a, b) => a + b) < 0.8);
});

test('a phone tap on Belfy pays the owed pop once, then later taps pout', () => {
  const a = unlocked(); a.engine.pop(); const pop = sig(a);
  const b = unlocked(); b.engine.pout(); const pout = sig(b);
  const r = rig();
  r.engine.pop();
  r.engine.unlock();
  r.base = r.ctx().nodes.length;
  r.engine.pout();
  assert.equal(sig(r), pop, 'the first tap is the pop');
  r.ctx().currentTime += 5;
  r.base = r.ctx().nodes.length;
  r.engine.pout();
  assert.equal(sig(r), pout, 'the next tap is the pout');
  r.ctx().currentTime += 5;
  r.base = r.ctx().nodes.length;
  r.engine.pout();
  assert.equal(sig(r), pout, 'and the pop is not owed again');
});

test('a tap while the context is not running keeps the pop owed until it runs', () => {
  const made = [];
  const engine = createSound(class extends FakeCtx { constructor() { super(); made.push(this); } resume() { return Promise.resolve(); } }, memory());
  engine.pop();
  engine.unlock();
  const ctx = made[0];
  const base = ctx.nodes.length;
  engine.pout();
  assert.equal(ctx.nodes.length, base, 'suspended: silent');
  ctx.state = 'running';
  engine.pout();
  const popSources = ctx.nodes.slice(base).filter((n) => n instanceof Osc).length;
  assert.equal(popSources, 2, 'the first running tap plays the low hum, a fundamental and its octave');
});

test('every noise source starts inside its buffer', () => {
  for (const name of NAMES) {
    const r = unlocked();
    play(r, name, name === 'boing' ? 1 : undefined);
    for (const s of added(r).filter((n) => n instanceof Buf)) {
      assert.ok(s.offsets[0] >= 0 && s.offsets[0] < s.buffer.duration, `${name}: noise start offset ${s.offsets[0]} must be inside the ${s.buffer.duration} s buffer`);
    }
  }
});

test('the Nokia keys hum on a mouse click and on a tap, and never answer with the plain tap sound', () => {
  for (const pointerType of ['mouse', 'touch']) {
    const h = house();
    h.fire('click', hitEvent('.nokia', { pointerType }));
    assert.equal(h.calls.filter((c) => c[0] === 'hum').length, 1, `${pointerType} click hums once`);
    assert.equal(h.calls.filter((c) => c[0] === 'tap').length, 0, `${pointerType} click is not a plain tap`);
  }
});

test('the big seal pouts when pressed and hums when a mouse lets go, so a tap on her always answers once', () => {
  const m = house();
  m.fire('pointerdown', hitEvent('.win-logo'));
  assert.deepEqual([m.calls.filter((c) => c[0] === 'pout').length, m.calls.filter((c) => c[0] === 'hum').length], [1, 0], 'the press pouts');
  m.fire('click', hitEvent('.win-logo'));
  assert.deepEqual([m.calls.filter((c) => c[0] === 'pout').length, m.calls.filter((c) => c[0] === 'hum').length], [1, 1], 'the release hums');
  const t = house();
  t.fire('pointerdown', hitEvent('.win-logo', { pointerType: 'touch' }));
  t.fire('click', hitEvent('.win-logo', { pointerType: 'touch' }));
  assert.deepEqual([t.calls.filter((c) => c[0] === 'pout').length, t.calls.filter((c) => c[0] === 'hum').length], [1, 0], 'a finger tap pouts once and is not doubled by a hum');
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

test('Enter and Space on Belfy are told apart in one place: the page script, which tells the sound table with two plain events, so no global is shared between the scripts', () => {
  assert.doesNotMatch(src, /\be\.key\b|globalThis\.pressing/, 'sound.js keeps no copy of the key check and reads no global from the page script');
  assert.doesNotMatch(readFileSync(new URL('../app.js', import.meta.url), 'utf8'), /globalThis\.pressing/);
  const down = table.find(([ev, sel]) => ev === 'belfy-press' && sel === '.win-logo');
  const up = table.find(([ev, sel]) => ev === 'belfy-let-go' && sel === '.win-logo');
  assert.deepEqual([down[2], up[2]], ['pout', 'hum']);
  assert.equal(table.some(([ev, sel]) => (ev === 'keydown' || ev === 'keyup') && sel === '.win-logo'), false, 'the table never reads keys itself');
});
