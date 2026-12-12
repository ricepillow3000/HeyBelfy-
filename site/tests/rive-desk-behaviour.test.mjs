import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import { createSound } from '../sound.js';
import { FakeCtx, memory } from './fake-audio.mjs';
import { table } from '../sound.js';

const code = readFileSync(new URL('../app.js', import.meta.url), 'utf8');
const flush = async () => { for (let i = 0; i < 12; i++) await Promise.resolve(); };
const near = (a, b, msg) => assert.ok(Math.abs(a - b) < 0.01, `${msg}: ${a} is not ${b}`);

const node = (extra = {}) => {
  const heard = {};
  return {
    heard,
    style: { getPropertyValue: () => '', setProperty() {} },
    classList: { added: [], add(c) { this.added.push(c); }, remove() {} },
    addEventListener(type, fn) { (heard[type] ??= []).push(fn); },
    removeEventListener(type, fn) { heard[type] = (heard[type] ?? []).filter((f) => f !== fn); },
    fire(type, e) {
      const event = { pointerType: 'mouse', button: 0, pointerId: 1, clientX: 0, clientY: 0, prevented: false, preventDefault() { this.prevented = true; }, ...e };
      for (const fn of [...(heard[type] ?? [])]) fn(event);
      return event;
    },
    querySelector: () => null,
    getAttribute(name) { return this.attrs?.[name] ?? null; },
    setAttribute() {},
    after() {},
    ...extra,
  };
};

const origin = [90, 140];
const sizes = { HarpPup: [420, 409], Swim: [420, 491], Rock: [420, 312], Scrap: [120, 56] };

const boot = ({ motion = true, wide = true, dpr = 2, turns = [5, -6, -4], late = false, sound, fail = {} } = {}) => {
  const fetched = [];
  const rives = [];
  const canvases = [];
  const scripts = [];
  const pageCanvases = [];
  const windowEvents = {};
  const svgs = [
    ['folder', 12, 8, 56, 37, 'left:17%;top:25rem;--r:-6deg'],
    ['trash', 10, 9, 44, 40, 'left:2.4rem;top:28rem'],
    ['ball', 10, 10, 40, 40, 'right:31%;top:29rem'],
    ['phone', 8, 14, 34, 60, 'left:23%;top:37rem;--r:12deg'],
  ].map(([name, cols, , w, h, style]) => node({
    attrs: { class: `toy toy-${name} float`, style },
    width: { baseVal: { value: w } },
    height: { baseVal: { value: h } },
    viewBox: { baseVal: { width: cols } },
    classList: Object.assign(['toy', `toy-${name}`, 'float'], { add(c) { this.added = [...(this.added ?? []), c]; } }),
  }));
  const sticks = [
    ['harp-pup', [300, 200], [160, 130]],
    ['swim', [900, 600], [140, 148]],
    ['rock', [200, 1400], [150, 78]],
  ].map(([name, at, [w, h]], i) => {
    const turn = turns[i];
    const s = node({
      offsetWidth: w,
      offsetHeight: h,
      popover: '',
      open: false,
      style: { inset: '', getPropertyValue: () => '', setProperty() {} },
      classes: new Set(),
      rotation: `${turn}deg`,
      captured: [],
      setPointerCapture(id) { this.captured.push(id); },
      showPopover() {
        if (!this.popover) throw new Error('NotSupportedError: set the popover attribute first');
        if (this.open) throw new Error('InvalidStateError: already open');
        this.open = true;
      },
      spot() {
        const m = /^(-?[\d.]+)px auto auto (-?[\d.]+)px$/.exec(this.style.inset);
        if (!m) return at;
        const [x, y] = this.open ? [+m[2], +m[1]] : [origin[0] + +m[2], origin[1] + +m[1]];
        return [Math.round(x * 1e6) / 1e6, Math.round(y * 1e6) / 1e6];
      },
      getBoundingClientRect() {
        const [x, y] = this.spot();
        const a = (turn * Math.PI) / 180;
        const bw = w * Math.abs(Math.cos(a)) + h * Math.abs(Math.sin(a));
        const bh = w * Math.abs(Math.sin(a)) + h * Math.abs(Math.cos(a));
        const cx = x + w / 2 - sandbox.scrollX;
        const cy = y + h / 2 - sandbox.scrollY;
        return { left: cx - bw / 2, top: cy - bh / 2, width: bw, height: bh };
      },
    });
    s.classList = { add: (c) => s.classes.add(c), remove: (c) => s.classes.delete(c) };
    s.querySelector = (sel) => (sel === 'canvas' ? s.art ?? null : null);
    s.img = node({ attrs: { src: `img/seal-${name}.png` }, parentElement: s, after(c) { c.parent = s; s.art = c; } });
    return s;
  });
  const hero = node({ querySelector: () => node() });
  const figure = node({ className: 'window float win-ocean' });
  const bar = node({ className: 'window-bar', up: figure });
  const ocean = node({ className: 'ocean', up: figure, parentElement: figure, lastElementChild: { after(c) { c.up = ocean; } } });
  const seals = [
    ['--blink:.4s', 'desk'],
    ['--blink:2.6s', 'desk'],
  ].map(([style, where]) => node({
    attrs: { class: 'px-seal', style },
    style: { getPropertyValue: (name) => style.split(';').map((d) => d.split(':')).find(([k]) => k === name)?.[1] ?? '' },
    getClientRects: () => (where === 'desk' && !wide ? [] : [{}]),
  }));
  const observers = [];
  const desk = { getBoundingClientRect: () => ({ top: 0, bottom: 2000 }) };
  const sandbox = {
    belfySound: sound,
    URLSearchParams,
    location: { search: '' },
    devicePixelRatio: dpr,
    scrollX: 0,
    scrollY: 0,
    addEventListener(type, fn) { (windowEvents[type] ??= []).push(fn); },
    matchMedia: (q) => ({ matches: q.includes('min-width') ? wide : motion }),
    getComputedStyle: (el) => ({ position: 'absolute', rotate: el.rotation ?? 'none' }),
    fetch: async (url) => {
      fetched.push(url);
      if (fail[url] === 'abort') throw new TypeError('Failed to fetch');
      if (fail[url] === '404') return { ok: false, arrayBuffer: async () => Object.assign(new ArrayBuffer(8), { url: 'junk' }) };
      const buffer = Object.assign(new ArrayBuffer(8), { url });
      return { ok: true, arrayBuffer: async () => buffer };
    },
    ResizeObserver: class { constructor(fn) { observers.push(fn); } observe() {} },
    IntersectionObserver: class { observe() {} unobserve() {} },
    rive: {
      RuntimeLoader: { setWasmUrl() {}, setWasmFallbackUrl() {} },
      EventType: { RiveEvent: 'riveevent' },
      Rive: class {
        constructor(opts) {
          this.opts = opts;
          this.sizes = [];
          this.log = [];
          this.tugs = 0;
          this.heardEvents = {};
          const watch = (name, v) => ({ get value() { return v; }, set value(x) { v = x; this.owner.log.push([name, x]); }, owner: this });
          const clipping = opts.buffer?.url === 'rive/clippings.riv';
          this.models = opts.buffer?.url === 'rive/sea.riv'
            ? { blinkDelay: watch('blinkDelay', -1) }
            : clipping
            ? { carried: watch('carried', false), side: watch('side', 1) }
            : { held: { value: false }, hover: { value: false, on() {} }, down: { value: false, on() {} }, ...(opts.artboard === 'Ball' && { spin: { value: 1 } }) };
          this.artboard = { node: () => ({ x: 0, y: 0, rotation: 0 }) };
          this.viewModelInstance = {
            boolean: (n) => this.models[n],
            number: (n) => this.models[n] ?? null,
            trigger: (n) => ({ trigger: () => this.fireTrigger(n) }),
          };
          rives.push(this);
        }
        fireTrigger(n) {
          this.log.push(n === 'tug' ? [n, this.models.side.value] : [n]);
          if (n === 'retape') this.tugs = 0;
          if (n === 'tug' && ++this.tugs === 3) {
            if (late) this.waiting = true;
            else this.deliver();
          }
        }
        deliver() {
          this.waiting = false;
          for (const fn of this.heardEvents.riveevent ?? []) fn({ data: { name: 'ripped' } });
        }
        on(type, fn) { (this.heardEvents[type] ??= []).push(fn); }
        cleanup() { this.cleaned = (this.cleaned ?? 0) + 1; }
        get bounds() { const [maxX, maxY] = sizes[this.opts.artboard]; return { minX: 0, minY: 0, maxX, maxY }; }
        resizeToCanvas() { this.sizes.push([this.opts.canvas.width, this.opts.canvas.height]); }
      },
    },
    document: {
      addEventListener() {},
      readyState: 'complete',
      documentElement: { clientWidth: 1600, scrollHeight: 3000, classList: { add() {}, remove() {}, contains: () => false } },
      body: { lastElementChild: { after(c) { pageCanvases.push(c); } } },
      head: { append: (s) => scripts.push(s) },
      querySelector: (sel) => (sel === '.win-logo' ? hero : sel === '.ocean' ? ocean : sel === '#waitlist-form' ? node({ querySelector: () => node() }) : node()),
      querySelectorAll: (sel) => (sel === 'svg.toy' ? svgs : sel === 'svg.px-seal' ? seals : sel === 'img.clip' ? sticks.map((s) => s.img) : sel === '.stick[popover], canvas.scrap' ? [...sticks.filter((s) => s.popover), ...pageCanvases] : []),
      createElement: (tag) => {
        if (tag !== 'canvas') return node();
        const c = node({
          style: { getPropertyValue: () => '', setProperty() {} },
          getBoundingClientRect() {
            const m = /^(-?[\d.]+)px auto auto (-?[\d.]+)px$/.exec(this.style.inset ?? '');
            if (m) return { left: +m[2] - sandbox.scrollX, top: +m[1] - sandbox.scrollY, width: this.offsetWidth, height: this.offsetHeight };
            if (this.rect) return this.rect;
            if (this.parent) {
              const r = this.parent.getBoundingClientRect();
              return { left: r.left - 0.13 * r.width, top: r.top - 0.5 * r.height, width: 1.26 * r.width, height: 1.9 * r.height };
            }
            return { left: 100, top: 80, width: this.offsetWidth, height: this.offsetHeight };
          },
          getAttribute() { return null; },
          removeAttribute() {},
          remove() {
            this.removed = (this.removed ?? 0) + 1;
            if (pageCanvases.includes(this)) pageCanvases.splice(pageCanvases.indexOf(this), 1);
          },
          closest: () => desk,
          captured: [],
          setPointerCapture(id) { this.captured.push(id); },
        });
        Object.defineProperties(c, {
          offsetWidth: { get: () => (String(c.style.width).endsWith('%') ? (c.parent.offsetWidth * parseFloat(c.style.width)) / 100 : parseFloat(c.style.width) || 272) },
          offsetHeight: {
            get: () => {
              const [w, h] = String(c.style.aspectRatio ?? '').split('/').map(Number);
              return h ? (c.offsetWidth * h) / w : parseFloat(c.style.height) || 272;
            },
          },
        });
        for (const side of ['width', 'height']) {
          let size = 300;
          Object.defineProperty(c, side, { get: () => size, set(v) { size = v; c.writes = (c.writes ?? 0) + 1; } });
        }
        canvases.push(c);
        return c;
      },
    },
  };
  vm.runInNewContext(code, sandbox);
  const env = {
    fetched, rives, canvases, scripts, observers, svgs, sandbox, sticks, pageCanvases, windowEvents, svgSeals: seals, ocean, bar, figure,
    load() { for (const r of rives) if (!r.loaded) { r.loaded = true; r.opts.onLoad(); } },
    async start() {
      scripts[0]?.onload();
      await flush();
      env.load();
      return env.toys();
    },
    toys: () => rives.filter((r) => r.opts.buffer?.url === 'rive/desk.riv'),
    clips: () => rives.filter((r) => r.opts.buffer?.url === 'rive/clippings.riv' && r.opts.artboard !== 'Scrap'),
    scraps: () => rives.filter((r) => r.opts.artboard === 'Scrap'),
    seals: () => rives.filter((r) => r.opts.artboard === 'Seal'),
    sea: () => rives.filter((r) => r.opts.buffer?.url === 'rive/sea.riv'),
    belfy: () => rives.find((r) => r.opts.stateMachine === 'Belfy'),
    hero,
  };
  return env;
};

const pull = (s, [x, y], [toX, toY], opts = {}) => {
  s.fire('pointerdown', { clientX: x, clientY: y, ...opts });
  return s.fire('pointermove', { clientX: toX, clientY: toY, ...opts });
};
const letGo = (s, [x, y], opts = {}) => s.fire('pointerup', { clientX: x, clientY: y, ...opts });
const rip = (s, from = [350, 250]) => {
  pull(s, from, [from[0] - 30, from[1]]);
  letGo(s, [from[0] - 30, from[1]]);
  pull(s, from, [from[0] + 30, from[1]]);
  letGo(s, [from[0] + 30, from[1]]);
  return pull(s, from, [from[0], from[1] + 30]);
};

test('Belfy and every toy load their own file, state machine and artboard, sharing one fetch of desk.riv', async () => {
  const env = boot();
  const toys = await env.start();
  assert.equal(toys.length, 4);
  assert.deepEqual(env.fetched, ['rive/crt.riv', 'rive/desk.riv', 'rive/clippings.riv', 'rive/sea.riv'], 'the glass is fetched first so the power-on shows soonest, then one fetch for every toy, clipping and seal');
  assert.ok(toys.every((t) => t.opts.buffer === toys[0].opts.buffer), 'the same bytes are shared');
  assert.deepEqual(toys.map((t) => [t.opts.artboard, t.opts.stateMachine]), ['Folder', 'Trash', 'Ball', 'Phone'].map((n) => [n, n]));
  assert.ok(toys.every((t) => t.opts.isTouchScrollEnabled === true));
  assert.deepEqual(env.svgs.map((s) => s.classList.added.at(-1)), Array(4).fill('rive-on'), 'each svg steps aside once loaded');
  const belfy = env.belfy();
  assert.equal(belfy.opts.src, 'rive/belfy.riv');
  assert.equal(belfy.opts.isTouchScrollEnabled, true);
  assert.deepEqual(env.hero.classList.added, ['rive-on'], 'the hero swaps to the canvas');
});

test('Belfy, every toy and every clipping show, and draw at true device pixels, not at the rotated box', async () => {
  const env = boot({ dpr: 2 });
  await env.start();
  const all = [env.belfy(), ...env.toys(), ...env.clips()];
  assert.equal(all.length, 8);
  for (const r of all) {
    const c = r.opts.canvas;
    assert.equal(c.hidden, false, 'a loaded canvas is shown');
    assert.ok(r.sizes.length > 0, 'the player is told the new size');
    assert.deepEqual(r.sizes.at(-1), [Math.round(c.offsetWidth * 2), Math.round(c.offsetHeight * 2)], 'width and height are set before the player reads them');
  }
  env.sandbox.devicePixelRatio = 3;
  for (const fn of env.observers) fn();
  for (const r of all) assert.deepEqual(r.sizes.at(-1), [Math.round(r.opts.canvas.offsetWidth * 3), Math.round(r.opts.canvas.offsetHeight * 3)], 'a resize keeps it crisp');
});

test('a canvas stays hidden until its file has loaded', () => {
  const env = boot();
  env.scripts[0].onload();
  assert.equal(env.canvases.length, 1, 'only Belfy before the desk file arrives');
  assert.equal(env.canvases[0].hidden, true);
});

test('each canvas takes the svg place, size and rotation, with the pixel art padding', async () => {
  const env = boot();
  await env.start();
  const folder = env.canvases[1];
  assert.equal(folder.className, 'toy toy-folder float');
  assert.match(folder.style.cssText, /^left:17%;top:25rem;--r:-6deg$/);
  const pad = 20 * (56 / 48);
  assert.ok(Math.abs(parseFloat(folder.style.width) - (56 + pad * 2)) < 0.01);
  assert.ok(Math.abs(parseFloat(folder.style.height) - (37 + pad * 2)) < 0.01);
  assert.ok(Math.abs(parseFloat(folder.style.margin) + pad) < 0.01);
});

test('pressing holds, and only the finger that pressed can let go, on every toy', async () => {
  const env = boot();
  const toys = await env.start();
  for (const [i, toy] of toys.entries()) {
    const canvas = env.canvases[i + 1];
    const { held } = toy.models;
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
      canvas.fire('pointerdown', { pointerId: 1 });
      assert.equal(held.value, true, `held is set again after a ${type}`);
      canvas.fire(type, { pointerId: 7 });
      assert.equal(held.value, true, 'another finger lifting does not let go');
      canvas.fire(type, { pointerId: 1 });
      assert.equal(held.value, false, `${type} lets go`);
    }
    canvas.fire('pointerdown', { pointerId: 1 });
    canvas.fire('pointerdown', { pointerId: 2 });
    canvas.fire('pointerup', { pointerId: 2 });
    assert.equal(held.value, true, 'a second finger cannot take over the hold');
    canvas.fire('pointerup', { pointerId: 1 });
    assert.equal(held.value, false);
  }
});

test('only the ball has spin, and it spins the way it was dragged', async () => {
  const env = boot();
  const toys = await env.start();
  const ball = toys[2];
  const canvas = env.canvases[3];
  canvas.fire('pointerdown', { clientX: 100 });
  canvas.fire('pointerup', { clientX: 40 });
  assert.equal(ball.models.spin.value, -1);
  canvas.fire('pointerdown', { clientX: 100 });
  canvas.fire('pointerup', { clientX: 160 });
  assert.equal(ball.models.spin.value, 1);
  for (const i of [0, 1, 3]) {
    env.canvases[i + 1].fire('pointerdown', { clientX: 100 });
    env.canvases[i + 1].fire('pointerup', { clientX: 40 });
    assert.equal(toys[i].models.spin, undefined, 'the others have no spin to set');
    assert.equal(toys[i].models.held.value, false);
  }
});

test('a mouse press on a toy canvas still drags it like the svg did', async () => {
  const env = boot();
  await env.start();
  for (const canvas of env.canvases.slice(1, 5)) {
    canvas.fire('pointerdown', { pointerType: 'mouse', clientX: 10, clientY: 10 });
    assert.deepEqual(canvas.captured, [1], 'the drag code is wired on the canvas');
    assert.deepEqual(canvas.classList.added, ['lifted']);
  }
});

test('phones fetch only the clippings and reduced motion fetches and loads nothing', async () => {
  const phone = boot({ wide: false });
  await phone.start();
  assert.deepEqual(phone.fetched, ['rive/crt.riv', 'rive/clippings.riv', 'rive/sea.riv'], 'the toys are hidden on phones, the clippings and the seals are not');
  assert.equal(phone.toys().length, 0);
  assert.equal(phone.clips().length, 3);
  const calm = boot({ motion: false });
  await calm.start();
  assert.deepEqual(calm.fetched, []);
  assert.equal(calm.rives.length, 0);
  assert.equal(calm.scripts.length, 0, 'reduced motion does not even load the player');
});

test('each clipping plays the artboard named after its picture, at the size of the picture, and the picture steps aside', async () => {
  const env = boot();
  await env.start();
  const clips = env.clips();
  assert.deepEqual(clips.map((c) => c.opts.artboard), ['HarpPup', 'Swim', 'Rock']);
  assert.ok(clips.every((c) => c.opts.stateMachine === 'Clipping'), 'the player needs the state machine named, or it plays the first timeline instead');
  assert.ok(clips.every((c) => c.opts.buffer === clips[0].opts.buffer), 'one shared fetch');
  assert.ok(clips.every((c) => c.opts.isTouchScrollEnabled === true && c.opts.autoBind === true && c.opts.autoplay === true));
  for (const [i, c] of clips.entries()) {
    const stick = env.sticks[i];
    const [w, h] = sizes[c.opts.artboard];
    assert.ok(stick.classes.has('rive-on'), 'the css picture and tape step aside');
    assert.equal(c.opts.canvas.hidden, false);
    near(c.opts.canvas.offsetWidth, (stick.offsetWidth * w) / 332, 'the artboard is drawn at the scale of the picture');
    near(c.opts.canvas.offsetHeight, (stick.offsetWidth * h) / 332, 'and keeps its shape');
    const [tx, ty] = c.opts.canvas.style.translate.split(' ').map(parseFloat);
    near(tx, (-(w - 332) / 2 / w) * 100, 'the picture lands on the picture sideways');
    near(ty, (-70 / h) * 100, 'and from the top');
  }
});

test('a pull fires one tug with the side it was pulled to, and a plain press, a nudge or a long drag fire nothing more', async () => {
  const env = boot();
  await env.start();
  const [stick, other] = env.sticks;
  const [piece, otherPiece] = env.clips();
  stick.fire('pointerdown', { clientX: 350, clientY: 250 });
  stick.fire('pointermove', { clientX: 352, clientY: 251 });
  stick.fire('pointerup', { clientX: 352, clientY: 251 });
  assert.deepEqual(piece.log, [], 'a press with a tiny nudge is not a pull');
  pull(stick, [350, 250], [320, 250]);
  assert.deepEqual(piece.log, [['side', -1], ['tug', -1]], 'a pull to the left tugs with side -1, set before the tug');
  stick.fire('pointermove', { clientX: 200, clientY: 250 });
  stick.fire('pointermove', { clientX: 120, clientY: 250 });
  assert.equal(piece.log.length, 2, 'more dragging in the same press is still the same pull');
  letGo(stick, [120, 250]);
  piece.log.length = 0;
  pull(stick, [350, 250], [390, 250]);
  assert.deepEqual(piece.log, [['side', 1], ['tug', 1]], 'to the right is side 1');
  assert.equal(stick.open, false, 'tugs do not move the clipping out of its window');
  assert.equal(stick.style.inset, '');
  pull(other, [350, 250], [350, 210]);
  assert.deepEqual(otherPiece.log, [['side', 1], ['tug', 1]], 'straight up still sends exactly 1, never 0');
  assert.deepEqual(otherPiece.models.side.value, 1);
});

test('the third pull rips: the scrap drops, then the clipping follows the pointer from where it was', async () => {
  const env = boot();
  await env.start();
  const [stick] = env.sticks;
  const [piece] = env.clips();
  pull(stick, [350, 250], [320, 250]);
  letGo(stick, [320, 250]);
  pull(stick, [350, 250], [390, 250]);
  letGo(stick, [390, 250]);
  assert.equal(env.scraps().length, 0, 'no scrap before the rip');
  assert.deepEqual(piece.log.filter(([n]) => n === 'carried'), [], 'not carried before the rip');
  pull(stick, [350, 250], [350, 280]);
  assert.equal(env.scraps().length, 1, 'one scrap for the rip');
  assert.deepEqual(piece.log.filter(([n]) => n === 'carried'), [['carried', true]], 'carried while the pointer is still down');
  assert.equal(stick.open, true, 'it leaves its window so it can go anywhere');
  assert.equal(stick.spot().join(), '300,200', 'it does not jump when it is picked up');
  stick.fire('pointermove', { clientX: 450, clientY: 330 });
  assert.equal(stick.spot().join(), '400,250', 'it follows the pointer by the same distance');
});

test('it follows a finger too, and the browser is never told to stop a scroll', async () => {
  const env = boot();
  await env.start();
  const [stick] = env.sticks;
  const touch = { pointerType: 'touch', pointerId: 5 };
  const events = [];
  for (let n = 0; n < 2; n++) {
    events.push(pull(stick, [350, 250], [320, 250], touch));
    events.push(letGo(stick, [320, 250], touch));
  }
  events.push(pull(stick, [350, 250], [380, 250], touch));
  events.push(stick.fire('pointermove', { ...touch, clientX: 380, clientY: 400 }));
  assert.equal(stick.spot().join(), '300,350', 'once it is carried a finger can go straight down, up or anywhere');
  events.push(letGo(stick, [380, 400], touch));
  assert.ok(events.every((e) => e.prevented === false), 'nothing calls preventDefault on a pointer event');
});

test('letting go drops it where it is, retapes it, and it takes three pulls to rip it again', async () => {
  const env = boot();
  await env.start();
  const [stick] = env.sticks;
  const [piece] = env.clips();
  rip(stick);
  stick.fire('pointermove', { clientX: 450, clientY: 330 });
  piece.log.length = 0;
  letGo(stick, [450, 330]);
  assert.deepEqual(piece.log, [['carried', false], ['retape']], 'carried ends, then the fresh tape goes on');
  assert.equal(stick.spot().join(), '400,250', 'it stays where it was let go');
  assert.equal(stick.classes.has('lifted'), false);
  stick.fire('pointermove', { clientX: 700, clientY: 700 });
  assert.equal(stick.spot().join(), '400,250', 'and does not follow a pointer that is up');
  piece.log.length = 0;
  pull(stick, [450, 300], [420, 300]);
  assert.deepEqual(piece.log, [['side', -1], ['tug', -1]], 'a new pull is a tug again, not a carry');
  assert.equal(stick.spot().join(), '400,250');
  letGo(stick, [420, 300]);
  pull(stick, [450, 300], [480, 300]);
  letGo(stick, [480, 300]);
  piece.log.length = 0;
  pull(stick, [450, 300], [450, 330]);
  assert.deepEqual(piece.log, [['side', 1], ['tug', 1], ['carried', true]], 'the third pull rips it again, and it can be moved again');
  stick.fire('pointermove', { clientX: 250, clientY: 330 });
  assert.equal(stick.spot().join(), '200,250', 'carried again to a new place');
  assert.equal(env.scraps().length, 2, 'every rip leaves its own scrap');
});

test('the rip event can arrive a moment late: still held it is carried from where the pointer is now, already let go it waits for the next pull', async () => {
  const env = boot({ late: true });
  await env.start();
  const [stick, other] = env.sticks;
  const [piece, otherPiece] = env.clips();
  rip(stick);
  assert.equal(stick.open, false, 'nothing is carried before the event');
  stick.fire('pointermove', { clientX: 360, clientY: 300 });
  piece.deliver();
  assert.equal(env.scraps().length, 1);
  assert.deepEqual(piece.log.filter(([n]) => n === 'carried'), [['carried', true]]);
  assert.equal(stick.spot().join(), '300,200', 'it is picked up where it is, with no jump');
  stick.fire('pointermove', { clientX: 460, clientY: 350 });
  assert.equal(stick.spot().join(), '400,250');
  letGo(stick, [460, 350]);
  rip(other);
  letGo(other, [350, 280]);
  otherPiece.log.length = 0;
  otherPiece.deliver();
  assert.equal(env.scraps().length, 2, 'the scrap drops either way');
  assert.deepEqual(otherPiece.log, [], 'let go before the event: nothing carried');
  assert.equal(other.open, false);
  other.fire('pointerdown', { clientX: 350, clientY: 280 });
  assert.deepEqual(otherPiece.log, [], 'a plain press does nothing');
  other.fire('pointermove', { clientX: 380, clientY: 290 });
  assert.deepEqual(otherPiece.log, [['carried', true]], 'the next pull carries instead of tugging');
  other.fire('pointerup', {});
  assert.deepEqual(otherPiece.log, [['carried', true], ['carried', false], ['retape']]);
});

test('the scrap lands at 211,50 of the artboard, scaled and turned like the clipping canvas', async () => {
  for (const turn of [0, 90, -6]) {
    const env = boot({ turns: [turn, 0, 0] });
    await env.start();
    env.sandbox.scrollY = 40;
    env.sandbox.scrollX = 25;
    const [stick] = env.sticks;
    const canvas = env.clips()[0].opts.canvas;
    canvas.rect = { left: 100, top: 80, width: canvas.offsetWidth, height: canvas.offsetHeight };
    rip(stick);
    const [scrap] = env.scraps();
    assert.ok(scrap, 'a scrap artboard is dropped');
    assert.equal(env.pageCanvases.length, 1, 'it is added to the page, not to the clipping');
    env.load();
    const k = canvas.offsetWidth / 420;
    const a = (turn * Math.PI) / 180;
    const [vx, vy] = [(211 - 210) * k, (50 - 409 / 2) * k];
    const cx = 100 + 25 + canvas.offsetWidth / 2 + vx * Math.cos(a) - vy * Math.sin(a);
    const cy = 80 + canvas.offsetHeight / 2 + 40 + vx * Math.sin(a) + vy * Math.cos(a);
    const s = scrap.opts.canvas.style;
    near(parseFloat(s.width), 120 * k, `width at turn ${turn}`);
    near(parseFloat(s.height), 56 * k, `height at turn ${turn}`);
    const [top, left] = s.inset.split(' ').filter((v) => v !== 'auto').map(parseFloat);
    near(left, cx - 60 * k, `left at turn ${turn}`);
    near(top, cy - 28 * k, `top at turn ${turn}`);
    near(parseFloat(s.rotate), turn, `turned at turn ${turn}`);
    assert.equal(scrap.opts.canvas.hidden, false, 'it shows once loaded');
    assert.equal(scrap.opts.buffer, env.clips()[0].opts.buffer, 'from the same file');
    assert.equal(scrap.opts.stateMachine, 'Scrap');
    assert.equal(scrap.opts.autoBind, false, 'the scrap has no view model to bind, and binding it logs an error');
  }
});

test('only six scraps stay on the page: the seventh frees the oldest one, its player and its canvas', async () => {
  const env = boot();
  await env.start();
  const [stick] = env.sticks;
  for (let n = 1; n <= 8; n++) {
    rip(stick);
    letGo(stick, [350, 280]);
    const scraps = env.scraps();
    assert.equal(scraps.length, n, 'a scrap player for every rip');
    const gone = scraps.filter((r) => r.cleaned);
    assert.equal(gone.length, Math.max(0, n - 6), `after ${n} rips, ${Math.max(0, n - 6)} are freed`);
    assert.deepEqual(gone, scraps.slice(0, gone.length), 'always the oldest');
    assert.ok(gone.every((r) => r.cleaned === 1 && r.opts.canvas.removed === 1), 'each is cleaned up once and its canvas removed once');
    assert.ok(scraps.slice(gone.length).every((r) => !r.cleaned && !r.opts.canvas.removed), 'the newest six stay alive');
  }
});

test('only the finger that pulled can pull, move or let go', async () => {
  const env = boot();
  await env.start();
  const [stick] = env.sticks;
  const [piece] = env.clips();
  stick.fire('pointerdown', { pointerId: 1, clientX: 350, clientY: 250 });
  stick.fire('pointerdown', { pointerId: 2, clientX: 350, clientY: 250 });
  stick.fire('pointermove', { pointerId: 2, clientX: 300, clientY: 250 });
  assert.deepEqual(piece.log, [], 'another finger cannot pull');
  stick.fire('pointermove', { pointerId: 1, clientX: 320, clientY: 250 });
  assert.equal(piece.log.length, 2);
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) stick.fire(type, { pointerId: 1 });
  pull(stick, [350, 250], [380, 250]);
  letGo(stick, [380, 250]);
  pull(stick, [350, 250], [350, 280]);
  piece.log.length = 0;
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
    stick.fire(type, { pointerId: 7 });
    assert.deepEqual(piece.log, [], `another finger's ${type} does not drop it`);
  }
  stick.fire('pointermove', { pointerId: 7, clientX: 900, clientY: 900 });
  assert.equal(stick.spot().join(), '300,200', 'another finger cannot move it');
  assert.ok(!stick.captured.includes(2), 'the second finger never took hold');
  stick.fire('pointerup', { pointerId: 1 });
  assert.deepEqual(piece.log, [['carried', false], ['retape']]);
});

test('a swipe that is not a pull still scrolls: it is cancelled by the browser, and nothing was lifted, tugged or blocked', async () => {
  const env = boot();
  await env.start();
  const [stick] = env.sticks;
  const [piece] = env.clips();
  const events = [stick.fire('pointerdown', { pointerType: 'touch', pointerId: 3, clientX: 350, clientY: 250 })];
  events.push(stick.fire('pointermove', { pointerType: 'touch', pointerId: 3, clientX: 352, clientY: 256 }));
  events.push(stick.fire('pointermove', { pointerType: 'touch', pointerId: 3, clientX: 356, clientY: 300 }));
  events.push(stick.fire('pointermove', { pointerType: 'touch', pointerId: 3, clientX: 360, clientY: 420 }));
  events.push(stick.fire('pointercancel', { pointerType: 'touch', pointerId: 3 }));
  events.push(stick.fire('lostpointercapture', { pointerType: 'touch', pointerId: 3 }));
  assert.deepEqual(piece.log, []);
  assert.equal(stick.open, false);
  assert.equal(stick.style.inset, '');
  assert.ok(events.every((e) => e.prevented === false));
  pull(stick, [350, 250], [320, 250], { pointerType: 'touch', pointerId: 4 });
  assert.equal(piece.log.length, 2, 'the next touch still works after a cancelled one');
});

test('a finger has to pull sideways: a mostly up and down swipe is a scroll and never counts as a tug', async () => {
  const env = boot();
  await env.start();
  const [stick] = env.sticks;
  const [piece] = env.clips();
  for (let i = 0; i < 4; i++) {
    pull(stick, [350, 250], [360, 300], { pointerType: 'touch', pointerId: 3 });
    stick.fire('pointercancel', { pointerType: 'touch', pointerId: 3 });
  }
  assert.deepEqual(piece.log, [], 'four scroll swipes tug nothing');
  pull(stick, [350, 250], [320, 262], { pointerType: 'touch', pointerId: 3 });
  assert.deepEqual(piece.log, [['side', -1], ['tug', -1]], 'a sideways pull with a little slope still tugs');
});

test('a cancel while it is carried drops it and puts the tape back, so it is never stuck in the air', async () => {
  const env = boot();
  await env.start();
  const [stick] = env.sticks;
  const [piece] = env.clips();
  rip(stick);
  piece.log.length = 0;
  stick.fire('pointercancel', {});
  assert.deepEqual(piece.log, [['carried', false], ['retape']]);
  assert.equal(stick.classes.has('lifted'), false);
});

test('reduced motion: no animation, but a pull still lifts the clipping and moves it, and letting go drops it', async () => {
  const env = boot({ motion: false });
  await env.start();
  const [stick] = env.sticks;
  stick.fire('pointerdown', { clientX: 350, clientY: 250 });
  stick.fire('pointermove', { clientX: 353, clientY: 250 });
  assert.equal(stick.open, false, 'a nudge is not a move');
  stick.fire('pointermove', { clientX: 380, clientY: 250 });
  assert.equal(stick.open, true, 'it lifts out of its window');
  assert.equal(stick.classes.has('lifted'), true);
  assert.equal(stick.spot().join(), '300,200', 'no jump');
  stick.fire('pointermove', { clientX: 480, clientY: 300 });
  assert.equal(stick.spot().join(), '400,250');
  stick.fire('pointerup', {});
  assert.equal(stick.classes.has('lifted'), false);
  assert.equal(stick.spot().join(), '400,250');
  stick.fire('pointerdown', { clientX: 450, clientY: 300 });
  stick.fire('pointermove', { clientX: 400, clientY: 300 });
  stick.fire('pointermove', { clientX: 350, clientY: 300 });
  assert.equal(stick.spot().join(), '350,250', 'and it can be picked up again, with no second showPopover');
  assert.equal(env.rives.length, 0);
  assert.deepEqual(env.fetched, []);
});

test('until its file arrives, or if it never does, a clipping still moves like the picture it is', async () => {
  const env = boot();
  const [stick] = env.sticks;
  pull(stick, [350, 250], [400, 250]);
  assert.equal(stick.open, true);
  assert.equal(stick.spot().join(), '300,200');
  stick.fire('pointermove', { clientX: 410, clientY: 260 });
  assert.equal(stick.spot().join(), '310,210');
});

test('a clipping can never be carried off the page, even turned on its side, and a smaller window pulls it back', async () => {
  const env = boot({ turns: [90, 0, 0] });
  await env.start();
  const [stick] = env.sticks;
  const inside = (width, height) => {
    const r = stick.getBoundingClientRect();
    return r.left >= -0.01 && r.top + env.sandbox.scrollY >= -0.01 && r.left + r.width <= width + 0.01 && r.top + r.height + env.sandbox.scrollY <= height + 0.01;
  };
  rip(stick);
  for (const [x, y] of [[-5000, -5000], [9000, 9000], [-5000, 9000], [9000, -5000], [350, 9000]]) {
    stick.fire('pointermove', { clientX: x, clientY: y });
    assert.ok(inside(1600, 3000), `carried to ${x},${y}`);
  }
  stick.fire('pointermove', { clientX: 9000, clientY: 400 });
  stick.fire('pointerup', {});
  env.sandbox.document.documentElement.clientWidth = 600;
  for (const fn of env.windowEvents.resize) fn();
  assert.ok(inside(600, 3000), 'a resize brings it back inside');
  env.sandbox.scrollY = 700;
  rip(stick);
  stick.fire('pointermove', { clientX: 300, clientY: 9000 });
  assert.ok(inside(600, 3000), 'with the page scrolled, the page is still the limit');
});

test('a smaller window pulls every scrap back onto the page too, so nothing widens it', async () => {
  const env = boot({ turns: [0, 0, 0] });
  await env.start();
  const [stick] = env.sticks;
  rip(stick);
  letGo(stick, [350, 280]);
  const scrap = env.scraps()[0].opts.canvas;
  const page = env.sandbox.document.documentElement;
  const inside = () => {
    const r = scrap.getBoundingClientRect();
    return r.left >= -0.01 && r.left + r.width <= page.clientWidth + 0.01 && r.top + env.sandbox.scrollY >= -0.01 && r.top + env.sandbox.scrollY + r.height <= page.scrollHeight + 0.01;
  };
  assert.ok(inside(), 'it starts on the page');
  page.clientWidth = 250;
  for (const fn of env.windowEvents.resize) fn();
  assert.ok(inside(), 'narrower: pulled in sideways');
  page.scrollHeight = 150;
  for (const fn of env.windowEvents.resize) fn();
  assert.ok(inside(), 'shorter: pulled in upwards');
  assert.ok(env.sticks[0].popover && scrap.style.inset, 'the clipping and the scrap both went through it');
});

test('with the page scrolled, a carried clipping still tracks the pointer exactly', async () => {
  const env = boot();
  await env.start();
  env.sandbox.scrollY = 300;
  env.sandbox.scrollX = 40;
  const [stick] = env.sticks;
  rip(stick);
  assert.equal(stick.spot().join(), '300,200', 'no jump when picked up scrolled');
  stick.fire('pointermove', { clientX: 450, clientY: 330 });
  assert.equal(stick.spot().join(), '400,250', 'the same distance the pointer moved');
  env.sandbox.scrollY = 500;
  env.sandbox.scrollX = 90;
  stick.fire('pointermove', { clientX: 450, clientY: 330 });
  assert.equal(stick.spot().join(), '450,450', 'scrolling while holding keeps it under the pointer');
});

test('any way a hold ends drops the carried clipping and retapes it, even losing the pointer capture alone', async () => {
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
    const env = boot();
    await env.start();
    const [stick] = env.sticks;
    const [piece] = env.clips();
    rip(stick);
    piece.log.length = 0;
    stick.fire(type, {});
    assert.deepEqual(piece.log, [['carried', false], ['retape']], type);
    assert.equal(stick.classes.has('lifted'), false, type);
  }
});

test('only the main button pulls or lifts: a right or middle press with movement does nothing', async () => {
  const env = boot();
  await env.start();
  const [stick] = env.sticks;
  const [piece] = env.clips();
  for (const button of [1, 2]) {
    pull(stick, [350, 250], [300, 250], { button });
    stick.fire('pointerup', { button });
  }
  assert.deepEqual(piece.log, []);
  assert.equal(stick.open, false);
  assert.deepEqual(stick.captured, [], 'it does not even take hold');
  pull(stick, [350, 250], [320, 250]);
  assert.equal(piece.log.length, 2, 'the main button still works');
});

test('the transparent artboard around a clipping counts too: it can never widen or lengthen the page', async () => {
  const env = boot({ turns: [-6, 0, 0] });
  await env.start();
  const [stick] = env.sticks;
  const art = env.clips()[0].opts.canvas;
  const page = env.sandbox.document.documentElement;
  const inside = () => {
    const r = art.getBoundingClientRect();
    const y = env.sandbox.scrollY;
    return r.left >= -0.01 && r.left + r.width <= page.clientWidth + 0.01 && r.top + y >= -0.01 && r.top + y + r.height <= page.scrollHeight + 0.01;
  };
  rip(stick);
  for (const [x, y] of [[9000, 400], [-9000, 400], [400, 9000], [400, -9000]]) {
    stick.fire('pointermove', { clientX: x, clientY: y });
    assert.ok(inside(), `carried to ${x},${y}`);
  }
  letGo(stick, [400, -9000]);
  page.clientWidth = 300;
  page.scrollHeight = 500;
  for (const fn of env.windowEvents.resize) fn();
  assert.ok(inside(), 'a smaller window pulls the whole artboard in');
});

test('a long press opens no menu', async () => {
  const env = boot();
  await env.start();
  for (const stick of env.sticks) assert.equal(stick.fire('contextmenu', {}).prevented, true);
});

const spy = () => {
  const calls = [];
  return { calls, ...Object.fromEntries(['tug', 'rip', 'carry', 'retape'].map((n) => [n, (...a) => calls.push([n, ...a])])) };
};

test('every clipping step makes its sound: tug with its side, rip, carry once, retape on drop', async () => {
  const sound = spy();
  const env = boot({ sound });
  await env.start();
  const [stick] = env.sticks;
  stick.fire('pointerdown', { clientX: 350, clientY: 250 });
  stick.fire('pointermove', { clientX: 352, clientY: 251 });
  stick.fire('pointerup', { clientX: 352, clientY: 251 });
  assert.deepEqual(sound.calls, [], 'a nudge is silent');
  pull(stick, [350, 250], [320, 250]);
  letGo(stick, [320, 250]);
  pull(stick, [350, 250], [390, 250]);
  letGo(stick, [390, 250]);
  assert.deepEqual(sound.calls, [['tug', -1], ['tug', 1]], 'one creak per tug, leaning the way it was pulled');
  pull(stick, [350, 250], [350, 280]);
  assert.deepEqual(sound.calls.slice(2), [['tug', 1], ['rip'], ['carry']], 'the third pull tugs, rips, then is carried');
  stick.fire('pointermove', { clientX: 450, clientY: 330 });
  stick.fire('pointermove', { clientX: 460, clientY: 340 });
  assert.equal(sound.calls.length, 5, 'moving it around makes no more sounds');
  letGo(stick, [460, 340]);
  assert.deepEqual(sound.calls.slice(5), [['retape']], 'dropping it re-tapes it');
});

test('a clipping with no player yet is carried and dropped without a crash, and the page works with no sound at all', async () => {
  const env = boot();
  await env.start();
  const [stick] = env.sticks;
  assert.doesNotThrow(() => { rip(stick); letGo(stick, [350, 280]); });
});

test('muted, the clipping sounds make no noise at all, and unmuted they do', async () => {
  const run = async (mute) => {
    const made = [];
    const engine = createSound(class extends FakeCtx { constructor() { super(); made.push(this); } }, memory());
    engine.unlock();
    if (mute) engine.toggle();
    const base = made[0].nodes.length;
    const env = boot({ sound: engine });
    await env.start();
    const [stick] = env.sticks;
    rip(stick);
    letGo(stick, [350, 280]);
    return made[0].nodes.length - base;
  };
  assert.ok(await run(false) > 0, 'sound on: the clipping makes noise');
  assert.equal(await run(true), 0, 'sound off: not one node is made');
});

test('reduced motion and a clipping not yet loaded still carry and retape with sound', async () => {
  for (const motion of [false, true]) {
    const sound = spy();
    const env = boot({ motion, sound });
    if (motion) env.scripts[0].onload();
    else await env.start();
    const [stick] = env.sticks;
    stick.fire('pointerdown', { clientX: 350, clientY: 250 });
    stick.fire('pointermove', { clientX: 380, clientY: 250 });
    stick.fire('pointermove', { clientX: 480, clientY: 300 });
    stick.fire('pointerup', {});
    assert.deepEqual(sound.calls, [['carry'], ['retape']], `motion ${motion}: moved and dropped with no player still sounds`);
  }
});

const bubble = (el, type = 'click') => { for (let n = el; n; n = n.up) n.fire(type, {}); };
const pokes = (r) => r.log.filter(([n]) => n === 'poke').length;
const styles = ['--blink:.4s', '--blink:2.6s'];

test('every seal that shows writes its blinkDelay from its --blink once, the moment it loads, 0 when it has none', async () => {
  const env = boot();
  env.scripts[0].onload();
  await flush();
  assert.deepEqual(env.sea().map((r) => r.log), [[], []], 'nothing is written before the instance loads');
  env.load();
  const seals = env.seals();
  assert.equal(seals.length, 2, 'one player per seal');
  assert.deepEqual(seals.map((r) => r.log), [0.4, 2.6].map((v) => [['blinkDelay', v]]), 'each seal writes its own delay, once');
  for (const fn of env.observers) fn();
  for (const r of seals) bubble(r.opts.canvas);
  assert.deepEqual(seals.map((r) => r.log.filter(([n]) => n === 'blinkDelay').length), [1, 1], 'a resize or a poke never rewrites the delay');
});

test('the two seals share one fetch of sea.riv, each with the Seal artboard and state machine', async () => {
  const env = boot();
  await env.start();
  assert.equal(env.fetched.filter((u) => u === 'rive/sea.riv').length, 1, 'one fetch of sea.riv');
  const sea = env.sea();
  assert.ok(sea.every((r) => r.opts.buffer === sea[0].opts.buffer && r.opts.isTouchScrollEnabled === true && r.opts.autoBind === true), 'shared bytes, a swipe still scrolls, the instance is bound');
  assert.deepEqual(sea.map((r) => [r.opts.artboard, r.opts.stateMachine]), [['Seal', 'Seal'], ['Seal', 'Seal']]);
});

test('a seal canvas takes its svg class and style, stays hidden until loaded, and only then does the svg step aside', async () => {
  const env = boot();
  env.scripts[0].onload();
  await flush();
  const cans = env.seals().map((r) => r.opts.canvas);
  assert.ok(cans.every((c) => c.hidden === true), 'hidden until the file loaded');
  assert.deepEqual(cans.map((c) => c.className), ['px-seal', 'px-seal']);
  assert.deepEqual(cans.map((c) => c.style.cssText), styles);
  assert.deepEqual(env.svgSeals.map((s) => s.classList.added ?? []), [[], []], 'the svgs stay until the file loaded');
  env.load();
  assert.ok(cans.every((c) => c.hidden === false));
  assert.deepEqual(env.svgSeals.map((s) => s.classList.added), [['rive-on'], ['rive-on']]);
});

test('a click pokes only the seal it landed on', async () => {
  const env = boot();
  await env.start();
  const seals = env.seals();
  bubble(seals[1].opts.canvas);
  assert.deepEqual(seals.map(pokes), [0, 1], 'only the clicked seal pokes');
});

test('seals draw at true device pixels, and a resize or a new ratio keeps them crisp', async () => {
  const env = boot({ dpr: 3 });
  await env.start();
  for (const r of env.sea()) assert.deepEqual(r.sizes.at(-1), [Math.round(r.opts.canvas.offsetWidth * 3), Math.round(r.opts.canvas.offsetHeight * 3)]);
  env.sandbox.devicePixelRatio = 1;
  for (const fn of env.observers) fn();
  for (const r of env.sea()) assert.deepEqual(r.sizes.at(-1), [Math.round(r.opts.canvas.offsetWidth), Math.round(r.opts.canvas.offsetHeight)]);
});

test('seals that the css hides on a phone are skipped, and the page still fetches sea.riv once', async () => {
  const env = boot({ wide: false });
  await env.start();
  assert.deepEqual(env.sea(), []);
  assert.equal(env.fetched.filter((u) => u === 'rive/sea.riv').length, 1);
});

test('reduced motion fetches no sea.riv and leaves every svg alone', async () => {
  const env = boot({ motion: false });
  await flush();
  assert.deepEqual(env.fetched, []);
  assert.equal(env.sea().length, 0);
  assert.deepEqual(env.svgSeals.map((s) => s.classList.added), [[], []]);
});

test('a sea.riv that never arrives leaves the svg seals in place, with nothing shown or poked', async () => {
  const env = boot();
  env.scripts[0].onload();
  await flush();
  assert.deepEqual(env.svgSeals.map((s) => s.classList.added), [[], []]);
  assert.ok(env.sea().every((r) => r.opts.canvas.hidden === true));
  assert.ok(env.sea().every((r) => r.log.length === 0));
});

test('the seal sound still fires from the new canvas', async () => {
  const env = boot();
  await env.start();
  const chain = (el) => { const out = []; for (let n = el; n; n = n.up) out.push(...(n.className?.split(' ') ?? [])); return out; };
  const heard = (el, ev, pointerType) => table.filter(([e, sel, , args = () => []]) => e === ev && /^\.[\w-]+$/.test(sel) && chain(el).includes(sel.slice(1)) && args({ pointerType, button: 0 })).map((r) => r[2]);
  const seal = env.seals()[1].opts.canvas;
  assert.deepEqual(heard(seal, 'pointerdown', 'mouse'), ['squeak']);
  assert.deepEqual(heard(seal, 'click', 'touch'), ['squeak']);
});

test('every player draws through the one shared offscreen WebGL context: Belfy, toys, clippings, scraps and seals', async () => {
  const env = boot();
  await env.start();
  rip(env.sticks[0]);
  env.load();
  assert.deepEqual([env.belfy(), ...env.toys(), ...env.clips(), ...env.scraps(), ...env.sea()].length, 1 + 4 + 3 + 1 + 2, 'every kind of player was made');
  assert.deepEqual(env.rives.filter((r) => r.opts.useOffscreenRenderer !== true).map((r) => r.opts.artboard ?? r.opts.src), [], 'a player with its own context makes the browser drop the oldest ones');
});

const unhandled = async (run) => {
  const seen = [];
  const on = (reason) => seen.push(String(reason));
  process.on('unhandledRejection', on);
  try {
    const env = boot(run);
    await env.start();
    await new Promise((done) => setImmediate(done));
    return [env, seen];
  } finally {
    process.off('unhandledRejection', on);
  }
};

test('a sea.riv that answers 404 or never arrives leaves the svgs, makes no canvas and throws nothing', async () => {
  for (const kind of ['404', 'abort']) {
    const [env, seen] = await unhandled({ fail: { 'rive/sea.riv': kind } });
    assert.deepEqual(env.sea(), [], `${kind}: no seal or ocean player`);
    assert.deepEqual(env.svgSeals.map((s) => s.classList.added), [[], []]);
    assert.equal(env.toys().length + env.clips().length, 7, `${kind}: the toys and clippings still load`);
    assert.deepEqual(seen, [], `${kind}: nothing is thrown`);
  }
});

test('a desk.riv or clippings.riv that answers 404 or never arrives fails just as quietly, and the rest still loads', async () => {
  for (const url of ['rive/desk.riv', 'rive/clippings.riv']) for (const kind of ['404', 'abort']) {
    const [env, seen] = await unhandled({ fail: { [url]: kind } });
    const lost = url === 'rive/desk.riv' ? env.toys() : env.clips();
    assert.deepEqual(lost, [], `${url} ${kind}: its players are never made`);
    assert.equal(env.belfy() !== undefined && env.sea().length, 2, `${url} ${kind}: Belfy and the seals still load`);
    assert.deepEqual(env.rives.filter((r) => r.opts.buffer?.url === 'junk'), [], `${url} ${kind}: a 404 page is never fed to a player`);
    assert.deepEqual(seen, [], `${url} ${kind}: nothing is thrown`);
  }
});

test('a resize notice that changes nothing never rewrites a canvas size, which would wipe the frame an idle player drew', async () => {
  const env = boot();
  await env.start();
  const all = env.rives.map((r) => r.opts.canvas);
  const before = all.map((c) => c.writes);
  assert.ok(before.every((n) => n > 0), 'the first fit sizes every canvas');
  for (const fn of env.observers) fn();
  assert.deepEqual(all.map((c) => c.writes), before, 'the same size is not written again');
  const sizes = env.rives.map((r) => r.sizes.length);
  for (const fn of env.observers) fn();
  assert.deepEqual(env.rives.map((r) => r.sizes.length), sizes, 'and the player is not told about a size that did not change');
  env.sandbox.devicePixelRatio = 3;
  for (const fn of env.observers) fn();
  assert.ok(all.every((c, i) => c.writes > before[i]), 'a new pixel ratio still resizes every canvas');
  assert.ok(env.rives.every((r, i) => r.sizes.length === sizes[i] + 1), 'and tells each player once');
});

test('a toy is held only by the main button: a right or middle press does not hold it', async () => {
  const env = boot();
  const toys = await env.start();
  for (const [i, toy] of toys.entries()) {
    const canvas = env.canvases[i + 1];
    for (const button of [1, 2]) {
      canvas.fire('pointerdown', { pointerId: 1, button });
      assert.equal(toy.models.held.value, false, `button ${button} does not hold ${toy.opts.artboard}`);
    }
  }
});

test('every toy canvas can be moved with the arrow keys, like its svg', async () => {
  const env = boot();
  const toys = await env.start();
  assert.equal(toys.length, 4);
  for (const canvas of env.canvases.slice(1, 5)) assert.ok(canvas.heard.keydown?.length >= 1, 'arrow keys move it');
});

test('a clipping takes hold of the pointer that pressed it, so a drag can never be lost', async () => {
  const env = boot();
  await env.start();
  const [stick] = env.sticks;
  pull(stick, [350, 250], [320, 250], { pointerId: 4 });
  assert.deepEqual(stick.captured, [4]);
});

test('a toy lets go of its release listeners every time: after a press and a release nothing is left listening, so presses never pile up', async () => {
  const env = boot();
  await env.start();
  const canvas = env.canvases[1];
  const count = () => ['pointerup', 'pointercancel', 'lostpointercapture'].map((t) => (canvas.heard[t] ?? []).length);
  const base = count();
  for (let i = 0; i < 3; i++) {
    canvas.fire('pointerdown', { pointerId: 1 });
    canvas.fire('pointerup', { pointerId: 1 });
  }
  assert.deepEqual(count(), base);
});

test('once a clipping is carried a longer pull is not another tug: the rip fires once and carrying goes on, then dropping starts the count again', async () => {
  const env = boot();
  await env.start();
  const [stick] = env.sticks;
  const [piece] = env.clips();
  rip(stick);
  stick.fire('pointermove', { clientX: 500, clientY: 400 });
  stick.fire('pointermove', { clientX: 520, clientY: 420 });
  assert.equal(piece.log.filter(([n]) => n === 'tug').length, 3, 'no fourth tug while it is carried');
  assert.equal(piece.log.filter(([n]) => n === 'carried').length, 1, 'carried once');
});

test('a late second ripped signal while it is already being carried does not pick it up again', async () => {
  const env = boot();
  await env.start();
  const [stick] = env.sticks;
  const [piece] = env.clips();
  rip(stick);
  const carries = () => piece.log.filter(([n]) => n === 'carried').length;
  const before = [carries(), stick.spot().join()];
  for (const fn of piece.heardEvents.riveevent ?? []) fn({ data: { name: 'ripped' } });
  assert.deepEqual([carries(), stick.spot().join()], before, 'one carry, and it did not move');
});
