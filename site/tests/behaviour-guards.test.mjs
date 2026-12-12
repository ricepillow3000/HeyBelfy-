import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js } from './source.mjs';
import { declared, rulesIn, anim } from './css.mjs';
import { boot, node, flush } from './boot.mjs';
import worker from '../worker.js';
import { table, wire } from '../sound.js';

const LAYOUT = ['position', 'top', 'left', 'right', 'bottom', 'inset', 'display', 'width', 'height', 'margin', 'z-index', 'float', 'flex', 'grid-area'];
const has = (sel, name) => new RegExp(`\\.${name}(?![\\w-])`).test(sel);

test('B1: one class name, one meaning: every class app.js pulses only animates and never moves a box', () => {
  const names = new Set([...js.matchAll(/pulse\([^,()]+(?:\([^)]*\))?,\s*'([\w-]+)'(?:,\s*'[\w-]+')?\)/g)].map((m) => m[1]));
  for (const n of ['hop', 'ringing', 'dropped']) assert.ok(names.has(n), `app.js pulses ${n}`);
  for (const name of names) {
    for (const r of rulesIn()) {
      for (const sel of r.sels.filter((s) => has(s, name))) {
        const moved = LAYOUT.filter((k) => k in r.decls);
        assert.deepEqual(moved, [], `.${name} is only a pulse, but ${sel} sets ${moved.join(', ')}`);
      }
    }
  }
});

const secretsBoot = ({ storage = {}, moved = false } = {}) => {
  const sticker = node({ hidden: true });
  const style = {};
  const attrs = {};
  const mountain = node({
    moved,
    style: { getPropertyValue: (k) => style[k] ?? '', setProperty: (k, v) => { style[k] = v; } },
    getAnimations: () => [],
    getBoundingClientRect: () => ({ left: 100, right: 180, top: 200, bottom: 290 }),
    closest: (sel) => (sel === '.hero' ? { getBoundingClientRect: () => ({ top: 0, bottom: 800 }) } : null),
    setPointerCapture() {},
    removeEventListener() {},
  });
  mountain.setAttribute = (k, v) => { attrs[k] = String(v); };
  const env = boot({ storage, pieces: { '.mountain': mountain, '.word-note': sticker } });
  return { env, mountain, sticker, attrs };
};
test('B3: Enter and Space on the mountain always act, even right after a mouse drag, and a drag never leaks into the next press', () => {
  const k = secretsBoot({ moved: true });
  k.mountain.fire('click', { detail: 0 });
  assert.equal(k.mountain.classList.contains('planted'), true, 'a keyboard click after a drag plants the flag');
  const d = secretsBoot({ moved: true });
  d.mountain.fire('click', { detail: 1 });
  assert.equal(d.mountain.classList.contains('planted'), false, 'the click that ends a drag plants nothing');
  d.env.windowEvents.click[0]({ target: { closest: (sel) => (/\.mountain/.test(sel) ? d.mountain : null) }, detail: 1 });
  assert.equal(d.mountain.moved, false, 'and the click handler for every piece clears it after looking, so the next gesture starts clean');
  d.mountain.fire('click', { detail: 1 });
  assert.equal(d.mountain.classList.contains('planted'), true, 'the very next press plants it');
});

test('G1: the worker answers a honeypot hit with exactly the same reply as a real join, as JSON and as a form', async () => {
  const kv = () => { const m = new Map(); return { m, get: async (k) => m.get(k) ?? null, put: async (k, v) => { m.set(k, v); } }; };
  const send = (body, WAITLIST, json = true) => worker.fetch(new Request('https://heybelfy.test/api/waitlist', json
    ? { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }
    : { method: 'POST', headers: { 'content-type': 'application/x-www-form-urlencoded' }, body: new URLSearchParams(body).toString() }), { WAITLIST });
  const WAITLIST = kv();
  const real = await (await send({ email: 'a@b.co' }, kv())).json();
  const trap = await send({ email: 'bot@b.co', website: 'http://spam' }, WAITLIST);
  assert.deepEqual(await trap.json(), real, 'no ignored flag, nothing a bot can tell apart');
  assert.equal(WAITLIST.m.size, 0);
  const formReal = await send({ email: 'c@d.co' }, kv(), false);
  const formTrap = await send({ email: 'bot@b.co', website: 'x' }, kv(), false);
  assert.equal(formTrap.status, formReal.status);
  assert.equal(formTrap.headers.get('location'), formReal.headers.get('location'));
});

test('G1: the page decides a join was trapped from the hidden field, so a trapped join is never saved as a join day', async () => {
  const reply = async () => ({ ok: true, json: async () => ({ message: "You're on the list!" }) });
  const bot = boot({ fetch: reply, trapped: true });
  bot.form.fire('submit');
  await flush();
  assert.deepEqual(bot.storage, {}, 'the hidden field was filled in, so no join day');
  const real = boot({ fetch: reply });
  real.form.fire('submit');
  await flush();
  assert.ok(real.storage['heybelfy-joined']);
  assert.doesNotMatch(js, /\.ignored/, 'the page never reads a flag from the reply');
});

test('M45: the little word sticker closes when its button is pressed and not when anything else in it is', () => {
  const m = secretsBoot();
  m.sticker.hidden = false;
  m.sticker.fire('click', { target: { closest: () => null } });
  assert.equal(m.sticker.hidden, false);
  m.sticker.fire('click', { target: { closest: (s) => (s === 'button' ? {} : null) } });
  assert.equal(m.sticker.hidden, true);
});

test('M61: the ringing clock flashes once and not more', () => {
  const rule = rulesIn(css).find((r) => r.sels.includes('.ringing .clock'));
  const parts = rule.decls.animation.split(/\s+(?![^(]*\))/);
  assert.equal(anim('.ringing .clock', css).infinite, false);
  assert.ok(!parts.some((t) => /^\d+$/.test(t) || /^infinite$/.test(t)), `no repeat count in ${rule.decls.animation}`);
  assert.equal(rule.decls['animation-iteration-count'], undefined);
});

test('M63/M83: nothing on the page casts a drop shadow but the glossy buttons, the cards and the windows: every rule with a box-shadow, found by looking, not by a list', () => {
  const softButtons = new Set(['.glossy', '.glossy.button-main']);
  let seen = 0;
  for (const r of rulesIn()) {
    if (!r.decls['box-shadow']) continue;
    seen++;
    const outer = r.decls['box-shadow'].split(/,(?![^(]*\))/).map((x) => x.trim()).filter((x) => x !== 'none' && !x.startsWith('inset') && !/^var\(--(bevel|btn)(-in)?\)$/.test(x));
    for (const o of outer) {
      if (r.sels.every((s) => softButtons.has(s))) continue;
      if (o === 'var(--lift)' && r.sels.every((s) => ['.window', '.tile'].includes(s))) continue;
      if (['0 0 0 .75rem var(--white)', '0 0 0 calc(.75rem + 6px) var(--white)'].includes(o) && r.sels.join() === '.win-logo:focus-visible') continue;
      if (o === '0 0 0 1.5rem var(--ink)' && r.sels.join() === '.crt::after') continue;
      assert.match(o, /^0 0 0 ([12]px|\.5rem var\(--indigo\))/, `${r.sels.join(', ')} has an outer shadow: ${o}`);
    }
    assert.doesNotMatch(r.decls.filter ?? '', /drop-shadow/, `${r.sels} has a drop-shadow filter`);
  }
  assert.ok(seen >= 15, 'the check really looked at the page rules');
  assert.doesNotMatch(css, /filter:[^;}]*drop-shadow/);
});

test('M65: a keyboard focus ring is always drawn: a dotted two pixel outline, and nothing turns it off', () => {
  assert.equal(declared(':focus-visible').outline, '2px dotted var(--ink)');
  for (const r of rulesIn()) {
    if (r.sels.some((s) => /:focus/.test(s))) assert.doesNotMatch(r.decls.outline ?? '', /^(none|0)/, `${r.sels} turns the ring off`);
  }
});

test('M70: the trap field for bots can never be reached by a person: off screen, out of the tab order, hidden from readers, not autofilled', () => {
  const field = html.match(/<input name="website"[^>]*>/)[0];
  assert.match(field, /tabindex="-1"/);
  assert.match(field, /autocomplete="off"/);
  assert.match(html, /<div class="hp" aria-hidden="true">/);
  assert.equal(declared('.hp').left, '-9999px');
});

test('C3: the mood is quiet: it is plain text that changes, not a live region that speaks on every hover', () => {
  const open = [];
  for (const [tag, close, name] of html.slice(0, html.indexOf('class="mood"')).matchAll(/<(\/?)([a-z][\w-]*)[^>]*>/g)) {
    if (close) open.splice(open.findLastIndex((t) => t.name === name));
    else if (!/^(input|img|br|meta|link|source|hr|path|rect|circle)$/.test(name) && !tag.endsWith('/>')) open.push({ name, tag });
  }
  for (const { tag } of open) assert.doesNotMatch(tag, /role="(status|alert|log)"|aria-live/, `the mood sits inside ${tag}, which reads it out on every hover`);
  assert.doesNotMatch(js, /aria-live|role.*status/);
});

const riveBoot = () => {
  const made = [];
  const hero = node({ querySelector: () => node({ after() {} }) });
  const env = boot({ pieces: { '.win-logo': hero }, fetch: () => new Promise(() => {}) });
  class Rive {
    constructor(o) { this.o = o; this.heard = {}; this.paused = false; this.viewModelInstance = { boolean: () => ({ on() {}, value: false }) }; this.artboard = { node: () => ({ rotation: 0, x: 0, y: 0 }) }; made.push(this); }
    pause() { this.paused = true; }
    play() { this.paused = false; }
    resizeToCanvas() {}
    cleanup() {}
    on(type, fn) { (this.heard[type] ??= []).push(fn); }
  }
  env.sandbox.rive = { Rive, RuntimeLoader: { setWasmUrl() {}, setWasmFallbackUrl() {} }, EventType: { Advance: 'advance' } };
  env.windowEvents.load[0]();
  env.appended[0].onload();
  made[0].o.onLoad();
  const view = (on) => env.observers.forEach((o) => o.fn([{ target: made[0].o.canvas, isIntersecting: on, intersectionRatio: on ? 1 : 0 }], o));
  return { env, piece: made[0], view };
};

test('C4: a Rive canvas pauses when it leaves the screen and plays when it comes back', () => {
  const { piece, view } = riveBoot();
  view(false);
  assert.equal(piece.paused, true, 'off screen means paused');
  view(true);
  assert.equal(piece.paused, false, 'back on screen means playing');
});

test('C4: a canvas that went to sleep after an idle hold wakes when the press ends, by release, cancel or a lost capture, so a held trash lid closes without a move', () => {
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
    const { piece, view } = riveBoot();
    view(true);
    for (const fn of piece.heard.advance) fn({ data: 3 });
    assert.equal(piece.paused, true, 'idle for 2.5 seconds puts it to sleep');
    piece.o.canvas.fire(type, { pointerId: 1 });
    assert.equal(piece.paused, false, `${type} wakes it`);
  }
});

test('C4: a Rive canvas pauses while the tab is hidden even when it is on screen, and plays when the tab is back', () => {
  const { env, piece, view } = riveBoot();
  view(true);
  const doc = env.sandbox.document;
  doc.hidden = true;
  doc.fire('visibilitychange');
  assert.equal(piece.paused, true, 'hidden tab');
  view(true);
  assert.equal(piece.paused, true, 'an observer report cannot wake a hidden tab');
  doc.hidden = false;
  doc.fire('visibilitychange');
  assert.equal(piece.paused, false, 'tab back');
});

test('C5: one joined key, one show, and the mountain sounds live in sound.js', () => {
  assert.equal((js.match(/'heybelfy-joined'/g) || []).length, 1, 'the key is written once, as JOINED');
  assert.equal((js.match(/const show = /g) || []).length, 1, 'no second show hiding the first');
  assert.doesNotMatch(js, /belfySound\??\.(whoosh|yodel|jingle)/, 'whoosh, yodel and jingle are played from sound.js');
});

test('C5: the table plays the whoosh for a mouse or a finger and the yodel after a real drag, and the flag going up plays the jingle', () => {
  const whoosh = table.find(([ev, sel, name]) => ev === 'pointerdown' && sel === '.mountain' && name === 'whoosh');
  assert.ok(whoosh[3]({ pointerType: 'mouse', button: 0 }));
  assert.ok(whoosh[3]({ pointerType: 'touch', button: 0 }));
  const yodel = table.find(([ev, sel, name]) => ev === 'pointerup' && sel === '.mountain' && name === 'yodel');
  assert.ok(yodel[3]({ target: { closest: () => ({ moved: true }) } }));
  assert.equal(yodel[3]({ target: { closest: () => ({ moved: false }) } }), false);
  const watchers = [];
  class Watch { constructor(fn) { this.fn = fn; watchers.push(this); } observe(el) { this.el = el; } disconnect() {} }
  const flag = { classList: { up: false, contains() { return this.up; } } };
  const els = { '.speaker': { setAttribute() {} }, '.win-logo': { classList: { contains: () => false } }, '.mountain': flag };
  const heard = [];
  wire({ addEventListener() {}, removeEventListener() {}, querySelector: (s) => els[s], querySelectorAll: () => [] }, new Proxy({ muted: false }, { get: (t, k) => t[k] ?? ((...a) => heard.push([k, ...a])) }), Watch);
  const jingle = watchers.find((w) => w.el === flag);
  assert.ok(jingle, 'the flag is watched');
  flag.classList.up = true;
  jingle.fn();
  jingle.fn();
  assert.deepEqual(heard.filter((h) => h[0] === 'jingle'), [['jingle']], 'one jingle per planting');
  flag.classList.up = false;
  jingle.fn();
  flag.classList.up = true;
  jingle.fn();
  assert.equal(heard.filter((h) => h[0] === 'jingle').length, 2, 'planting again later plays it again');
});

test('C4: Belfy rests after her intro so an idle page draws nothing, and wakes on a touch or a move, and on her real button for a key or a focus, never from the observer or a tab change', () => {
  const { env, piece, view } = riveBoot();
  const canvas = piece.o.canvas;
  const advance = (seconds) => (piece.heard.advance ?? []).forEach((fn) => fn({ data: seconds }));
  const doc = env.sandbox.document;
  view(true);
  advance(2.4);
  assert.equal(piece.paused, false, 'still in her intro');
  advance(0.2);
  assert.equal(piece.paused, true, 'after 2.5 seconds of drawing she rests');
  view(true);
  assert.equal(piece.paused, true, 'coming into view does not wake a rested canvas');
  doc.hidden = true;
  doc.fire('visibilitychange');
  doc.hidden = false;
  doc.fire('visibilitychange');
  assert.equal(piece.paused, true, 'a tab change does not wake it either');
  for (const type of ['pointerenter', 'pointermove', 'pointerdown']) {
    canvas.fire(type);
    assert.equal(piece.paused, false, `${type} wakes her`);
    advance(2.4);
    assert.equal(piece.paused, false, `${type} gives her a fresh 2.5 seconds`);
    advance(0.2);
    assert.equal(piece.paused, true, `and she rests again after ${type}`);
  }
  view(false);
  canvas.fire('pointermove');
  assert.equal(piece.paused, true, 'a move cannot wake a canvas that is off screen');
});
