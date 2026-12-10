import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const code = readFileSync(new URL('../app.js', import.meta.url), 'utf8');
const flush = async () => { for (let i = 0; i < 12; i++) await Promise.resolve(); };

const node = (extra = {}) => {
  const heard = {};
  return {
    heard,
    style: { getPropertyValue: () => '', setProperty() {} },
    classList: { added: [], add(c) { this.added.push(c); }, remove() {} },
    addEventListener(type, fn) { (heard[type] ??= []).push(fn); },
    removeEventListener(type, fn) { heard[type] = (heard[type] ?? []).filter((f) => f !== fn); },
    fire(type, e) { for (const fn of [...(heard[type] ?? [])]) fn({ pointerType: 'mouse', button: 0, pointerId: 1, clientX: 0, clientY: 0, ...e }); },
    querySelector: () => null,
    getAttribute(name) { return this.attrs?.[name] ?? null; },
    setAttribute() {},
    after() {},
    ...extra,
  };
};

const boot = ({ motion = true, wide = true, dpr = 2 } = {}) => {
  const fetched = [];
  const rives = [];
  const canvases = [];
  const scripts = [];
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
  const hero = node({ querySelector: () => node() });
  const observers = [];
  const desk = { getBoundingClientRect: () => ({ top: 0, bottom: 2000 }) };
  const sandbox = {
    URLSearchParams,
    location: { search: '' },
    devicePixelRatio: dpr,
    addEventListener() {},
    matchMedia: (q) => ({ matches: q.includes('min-width') ? wide : motion }),
    getComputedStyle: () => ({ position: 'absolute' }),
    fetch: async (url) => { fetched.push(url); return { arrayBuffer: async () => new ArrayBuffer(8) }; },
    ResizeObserver: class { constructor(fn) { observers.push(fn); } observe() {} },
    rive: {
      RuntimeLoader: { setWasmUrl() {}, setWasmFallbackUrl() {} },
      Rive: class {
        constructor(opts) {
          this.opts = opts;
          this.sizes = [];
          this.models = { held: { value: false }, ...(opts.artboard === 'Ball' && { spin: { value: 1 } }) };
          this.viewModelInstance = { boolean: (n) => this.models[n], number: (n) => this.models[n] ?? null };
          rives.push(this);
        }
        resizeToCanvas() { this.sizes.push([this.opts.canvas.width, this.opts.canvas.height]); }
      },
    },
    document: {
      readyState: 'complete',
      documentElement: { clientWidth: 1600 },
      head: { append: (s) => scripts.push(s) },
      querySelector: (sel) => (sel === '.win-logo' ? hero : sel === '#waitlist-form' ? node({ querySelector: () => node() }) : node()),
      querySelectorAll: (sel) => (sel === 'svg.toy' ? svgs : []),
      createElement: (tag) => {
        if (tag !== 'canvas') return node();
        const c = node({
          style: { getPropertyValue: () => '', setProperty() {} },
          getBoundingClientRect() { return { width: this.offsetWidth * 1.3, height: this.offsetHeight * 1.3 }; },
          getAttribute() { return null; },
          closest: () => desk,
          captured: [],
          setPointerCapture(id) { this.captured.push(id); },
        });
        Object.defineProperties(c, {
          offsetWidth: { get: () => parseFloat(c.style.width) || 272 },
          offsetHeight: { get: () => parseFloat(c.style.height) || 272 },
        });
        canvases.push(c);
        return c;
      },
    },
  };
  vm.runInNewContext(code, sandbox);
  return {
    fetched, rives, canvases, scripts, observers, svgs, sandbox,
    async start() {
      scripts[0]?.onload();
      await flush();
      for (const r of rives) r.opts.onLoad();
      return rives.filter((r) => r.opts.artboard);
    },
    belfy: () => rives.find((r) => r.opts.stateMachine === 'Belfy'),
    hero,
  };
};

test('Belfy and every toy load their own file, state machine and artboard, sharing one fetch of desk.riv', async () => {
  const env = boot();
  const toys = await env.start();
  assert.equal(toys.length, 4);
  assert.deepEqual(env.fetched, ['rive/desk.riv'], 'one fetch for every toy');
  assert.ok(toys.every((t) => t.opts.buffer === toys[0].opts.buffer), 'the same bytes are shared');
  assert.deepEqual(toys.map((t) => [t.opts.artboard, t.opts.stateMachine]), ['Folder', 'Trash', 'Ball', 'Phone'].map((n) => [n, n]));
  assert.ok(toys.every((t) => t.opts.isTouchScrollEnabled === true));
  assert.deepEqual(env.svgs.map((s) => s.classList.added.at(-1)), Array(4).fill('rive-on'), 'each svg steps aside once loaded');
  const belfy = env.belfy();
  assert.equal(belfy.opts.src, 'rive/belfy.riv');
  assert.equal(belfy.opts.isTouchScrollEnabled, true);
  assert.deepEqual(env.hero.classList.added, ['rive-on'], 'the hero swaps to the canvas');
});

test('Belfy and every toy show, and draw at true device pixels, not at the rotated box', async () => {
  const env = boot({ dpr: 2 });
  await env.start();
  const all = [env.belfy(), ...env.rives.filter((r) => r.opts.artboard)];
  assert.equal(all.length, 5);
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
  for (const canvas of env.canvases.slice(1)) {
    canvas.fire('pointerdown', { pointerType: 'mouse', clientX: 10, clientY: 10 });
    assert.deepEqual(canvas.captured, [1], 'the drag code is wired on the canvas');
    assert.deepEqual(canvas.classList.added, ['lifted']);
  }
});

test('phones and reduced motion fetch nothing for the toys', async () => {
  for (const opts of [{ wide: false }, { motion: false }]) {
    const env = boot(opts);
    await env.start();
    assert.deepEqual(env.fetched, [], JSON.stringify(opts));
    assert.equal(env.rives.filter((r) => r.opts.artboard).length, 0);
  }
  assert.equal(boot({ motion: false }).scripts.length, 0, 'reduced motion does not even load the player');
});
