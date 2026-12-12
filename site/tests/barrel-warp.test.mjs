import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html } from './source.mjs';
import { decodePng } from './png.mjs';
import { boot, node } from './boot.mjs';
import { makeDrawnAt } from './bend.mjs';

const filter = html.match(/<filter id="barrel"[\s\S]*?<\/filter>/)[0];
const mapUri = filter.match(/<feImage href="data:image\/png;base64,([^"]+)"/)[1];
const map = decodePng(Buffer.from(mapUri, 'base64'));
const chan = (x, y, c) => parseInt(map.at(x, y).slice(c * 2, c * 2 + 2), 16);
const scaleFor = (width) => Math.round(Math.min(48, 18 + Math.max(0, width - 375) * 30 / 1065));
const unit = makeDrawnAt({ width: 2, height: 2, scale: 2 });
const edge = (nx, ny) => {
  const length = Math.hypot(nx, ny);
  if (!length) return 0;
  const [x, y] = unit(nx + 1, ny + 1);
  return Math.hypot(nx + 1 - x, ny + 1 - y) / length;
};
const shift = (x, y, w, h, s) => {
  const nx = x / w * 2 - 1, ny = y / h * 2 - 1, grow = edge(nx, ny) * s / 2;
  return [-nx * grow, -ny * grow];
};
const SCREENS = [[1440, 900], [1280, 800], [768, 1024], [375, 812], [360, 740]];

test('the whole screen bends like glass: one displacement filter whose map grows smoothly from nothing in the middle to the corners, and the png is exactly the formula the tap remap uses', () => {
  assert.equal((html.match(/<filter id="barrel/g) || []).length, 1, 'one filter over the viewport');
  assert.match(filter, /color-interpolation-filters="sRGB"/, 'raw channel values, no gamma');
  assert.match(filter, /<feGaussianBlur in="map" stdDeviation="6" edgeMode="duplicate" result="soft"\/><feDisplacementMap in="SourceGraphic" in2="soft" scale="48" xChannelSelector="R" yChannelSelector="G"\/>/, 'the map alone is softened, so the bend changes smoothly from pixel to pixel and the lines step evenly; the page itself is never blurred');
  assert.match(filter, /<feImage [^>]*width="\d+" height="\d+" preserveAspectRatio="none"/, 'a map stretched to the screen, sized in pixels by the script');
  assert.deepEqual([map.w, map.h], [96, 96]);
  for (let j = 0; j < map.h; j++) for (let i = 0; i < map.w; i++) {
    const nx = (i + 0.5) / map.w * 2 - 1, ny = (j + 0.5) / map.h * 2 - 1, f = edge(nx, ny);
    assert.ok(Math.abs(chan(i, j, 0) - (127.5 - 127.5 * nx * f)) <= 1 && Math.abs(chan(i, j, 1) - (127.5 - 127.5 * ny * f)) <= 1, `map pixel ${i},${j} follows the formula`);
  }
});

test('the bend is about 3px at the 1440 edge midpoints so the nav, taskbar and footnote text barely shear, flat in the middle and about 34px at its corners, 1px and 13px at 375, like a real consumer CRT, nothing in the middle fifth, and it grows smoothly toward every edge', () => {
  const corner = (w, h) => Math.hypot(...shift(0, 0, w, h, scaleFor(w)));
  assert.ok(corner(1440, 900) >= 32 && corner(1440, 900) <= 36, `1440 corner ${corner(1440, 900).toFixed(1)}px`);
  assert.ok(corner(375, 812) >= 11 && corner(375, 812) <= 14, `375 corner ${corner(375, 812).toFixed(1)}px`);
  const mid = (w, h) => Math.hypot(...shift(w / 2, 0, w, h, scaleFor(w)));
  assert.ok(mid(1440, 900) >= 2.5 && mid(1440, 900) <= 4, `1440 edge midpoint ${mid(1440, 900).toFixed(1)}px`);
  assert.ok(mid(375, 812) >= 1 && mid(375, 812) <= 1.5, `375 edge midpoint ${mid(375, 812).toFixed(1)}px`);
  for (const [w, h] of SCREENS) {
    const s = scaleFor(w);
    let middle = 0;
    for (let y = h * 0.4; y <= h * 0.6; y += 4) for (let x = w * 0.4; x <= w * 0.6; x += 4) middle = Math.max(middle, Math.hypot(...shift(x, y, w, h, s)));
    assert.ok(middle <= 1.2, `${w}x${h}: the middle fifth moves ${middle.toFixed(2)}px, so text there stays crisp`);
    let last = 0;
    for (let k = 0; k <= 20; k++) {
      const d = Math.hypot(...shift(w / 2 + (w / 2) * (k / 20), h / 2 + (h / 2) * (k / 20), w, h, s));
      assert.ok(d >= last, `${w}x${h}: grows toward the corner`);
      last = d;
    }
    assert.ok(Math.hypot(...shift(w / 2, 0, w, h, s)) > 1 && Math.hypot(...shift(0, h / 2, w, h, s)) > 1, `${w}x${h}: straight edges still bow a little`);
  }
});

test('the bend bulges outward and never reads past the screen: bend a grid of probe lines and every line stays inside the picture and continuous, with no jump over 1px', () => {
  for (const [w, h] of SCREENS) {
    const s = scaleFor(w);
    const at = (i, j, c) => chan(Math.min(map.w - 1, Math.max(0, i)), Math.min(map.h - 1, Math.max(0, j)), c);
    const sample = (x, y, c) => {
      const u = x / w * map.w - 0.5, v = y / h * map.h - 0.5, i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j;
      return (at(i, j, c) * (1 - a) + at(i + 1, j, c) * a) * (1 - b) + (at(i, j + 1, c) * (1 - a) + at(i + 1, j + 1, c) * a) * b;
    };
    const source = (x, y) => [x + s * (sample(x, y, 0) / 255 - 0.5), y + s * (sample(x, y, 1) / 255 - 0.5)];
    for (const probe of [0.04, 0.3, 0.5, 0.7, 0.96]) {
      let [lastX, lastY] = [null, null];
      for (let k = 0; k <= 400; k++) {
        const along = k / 400;
        const [hx, hy] = source(along * (w - 1), probe * (h - 1));
        const [vx, vy] = source(probe * (w - 1), along * (h - 1));
        for (const v of [hx, vy]) assert.ok(v >= -0.5 && v <= (v === hx ? w : h) + 0.5, `${w}x${h}: a probe at ${probe} reads off the screen (${v.toFixed(1)})`);
        if (lastX !== null) {
          assert.ok(Math.abs(hx - lastX) <= (w / 400) + 1, `${w}x${h}: the horizontal probe line at ${probe} jumps ${Math.abs(hx - lastX).toFixed(2)}px`);
          assert.ok(Math.abs(vy - lastY) <= (h / 400) + 1, `${w}x${h}: the vertical probe line at ${probe} jumps ${Math.abs(vy - lastY).toFixed(2)}px`);
        }
        [lastX, lastY] = [hx, vy];
      }
    }
  }
});

const rig = ({ supported = true, width = 1440, height = 900, motion = true } = {}) => {
  const glass = node({ getBoundingClientRect: () => ({ left: 0, top: 0, width, height }) });
  const mapEl = node({ attrs: {}, setAttribute(k, v) { this.attrs[k] = v; } });
  const scaleEl = node({ attrs: {}, setAttribute(k, v) { this.attrs[k] = v; } });
  const watched = [];
  let fire = () => {};
  const env = boot({ motion, pieces: { '.crt': glass, '#barrel feImage': mapEl, '#barrel feDisplacementMap': scaleEl }, extra: { CSS: { supports: () => supported }, ResizeObserver: class { constructor(f) { fire = f; } observe(el) { watched.push(el); } } } });
  return { env, glass, mapEl, scaleEl, watched, fire: () => fire() };
};

test('fallback: a browser that cannot do the filter shows the page flat, with no warp class, no observer and no tap remap; one that can sizes the map and the strength to the glass and follows every resize', () => {
  const off = rig({ supported: false });
  assert.equal(off.watched.length, 0);
  assert.equal(off.env.docEl.classList.on.has('warp'), false);
  const on = rig();
  assert.deepEqual(on.watched, [on.glass]);
  on.fire();
  assert.deepEqual([on.mapEl.attrs.width, on.mapEl.attrs.height, on.scaleEl.attrs.scale], [1440, 900, 48]);
  assert.ok(on.env.docEl.classList.on.has('warp'));
  const phone = rig({ width: 375, height: 812 });
  phone.fire();
  assert.equal(phone.scaleEl.attrs.scale, 18, 'a phone bends about a third as much, enough to see');
});

const tap = (type, x, y, target) => ({ type, target, clientX: x, clientY: y, button: 0, buttons: 0, pointerId: 1, pointerType: 'mouse', isPrimary: true, constructor: class { constructor(t, init) { Object.assign(this, init, { type: t }); } }, stopped: 0, prevented: 0, preventDefault() { this.prevented++; }, stopPropagation() { this.stopped++; } });

test('tap remap: a tap on a drawn spot is sent to the element that is drawn there, even where the bend moved it, and nothing else is touched', () => {
  for (const [w, h] of SCREENS) {
    const r = rig({ width: w, height: h });
    r.fire();
    const s = scaleFor(w);
    const got = [];
    const doc = r.env.sandbox.document;
    for (const [sx, sy] of [[w * 0.05, h * 0.06], [w * 0.95, h * 0.94], [w * 0.5, h * 0.97], [w * 0.03, h * 0.5]]) {
      let px = sx, py = sy;
      for (let i = 0; i < 20; i++) { const [dx, dy] = shift(px, py, w, h, s); px = sx - dx; py = sy - dy; }
      const wanted = node();
      const other = node();
      doc.elementFromPoint = (x, y) => (Math.hypot(x - sx, y - sy) <= 0.6 ? wanted : null);
      wanted.heard = {};
      wanted.dispatchEvent = (ev) => { got.push([wanted, ev.type, ev.clientX, ev.clientY]); return true; };
      for (const type of ['pointerdown', 'pointerup', 'click']) {
        const ev = tap(type, px, py, other);
        for (const fn of doc.heard[type] ?? []) fn(ev);
        assert.equal(ev.prevented + ev.stopped, 2, `${w}x${h} ${type}: the original is stopped`);
      }
      assert.deepEqual(got.splice(0).map(([el, type]) => [el === wanted, type]), [[true, 'pointerdown'], [true, 'pointerup'], [true, 'click']], `${w}x${h}: a tap at the drawn spot of the thing at ${Math.round(sx)},${Math.round(sy)} reaches it`);
    }
    const mid = node();
    doc.elementFromPoint = () => mid;
    const quiet = tap('click', w / 2, h / 2, mid);
    for (const fn of doc.heard.click ?? []) fn(quiet);
    assert.equal(quiet.prevented + quiet.stopped, 0, `${w}x${h}: a tap on the right element is untouched`);
  }
});

test('the remapped copy keeps everything the press had: count, buttons, keys, pointer, and a drag of the matterhorn is not taken for the keyboard', () => {
  const r = rig({ width: 1440, height: 900 });
  r.fire();
  const doc = r.env.sandbox.document;
  const wanted = node();
  const button = node();
  const focused = [];
  button.focus = () => focused.push('button');
  wanted.focus = () => focused.push('inner');
  wanted.closest = (sel) => (/button/.test(sel) ? button : null);
  wanted.getBoundingClientRect = () => ({ left: 0, top: 0, right: 200, bottom: 200 });
  const sent = [];
  wanted.dispatchEvent = (ev) => { sent.push(ev); return true; };
  doc.elementFromPoint = () => wanted;
  for (const type of ['pointerdown', 'pointerup', 'click']) {
    const ev = { ...tap(type, 40, 40, node()), detail: 1, buttons: 1, shiftKey: true, ctrlKey: true, altKey: true, metaKey: true, pointerType: 'touch', pointerId: 7, isPrimary: false, button: 0 };
    for (const fn of doc.heard[type] ?? []) fn(ev);
    const copy = sent.pop();
    for (const key of ['detail', 'buttons', 'shiftKey', 'ctrlKey', 'altKey', 'metaKey', 'pointerType', 'pointerId', 'isPrimary', 'button']) assert.equal(copy[key], ev[key], `${type}: the copy keeps ${key}`);
    assert.deepEqual([copy.bubbles, copy.cancelable, copy.composed], [true, true, true]);
  }
  assert.deepEqual(focused, ['button'], 'a press that lands on an inner shape focuses the button around it, once, on the press only');
});

test('the taskbar buttons sit high enough that the bend never pushes them off the screen: the corner of the start button is drawn at least 12px inside the edge at every size', async () => {
  const { declaredAt } = await import('./css.mjs');
  const rem = (v) => parseFloat(v) * 16;
  for (const [w, h, wide] of [[1440, 900, 90], [1280, 800, 90], [768, 1024, 60], [375, 812, 23.4], [360, 740, 23.4]]) {
    const bar = rem(declaredAt(':root', wide)['--bar']);
    const lift = bar - 3 * 16 + 2;
    const bottom = h - lift;
    const left = h > w ? Math.max(4, 0.09 * w) : Math.max(4, 0.045 * w);
    const s = scaleFor(w);
    for (const x of [left, w - left]) {
      const [dx, dy] = shift(x, bottom, w, h, s);
      const drawnY = bottom - dy, drawnX = x - dx;
      assert.ok(drawnY <= h - 12 && drawnX >= 12 && drawnX <= w - 12, `${w}x${h}: a button corner at ${x},${bottom} is drawn at ${drawnX.toFixed(0)},${drawnY.toFixed(0)}`);
    }
  }
});

test('a drag ends where it began: the release and the click go to the element the press landed on, never to whatever is under the drop, so dropping a toy on the join pill cannot submit the form', () => {
  const r = rig({ width: 1440, height: 900 });
  r.fire();
  const doc = r.env.sandbox.document;
  const toy = node();
  const pill = node();
  const got = [];
  toy.dispatchEvent = (ev) => { got.push(['toy', ev.type]); return true; };
  pill.dispatchEvent = (ev) => { got.push(['pill', ev.type]); return true; };
  const fire = (type, x, y, over) => { doc.elementFromPoint = () => over; const ev = { ...tap(type, x, y, node()), detail: 1 }; for (const fn of doc.heard[type] ?? []) fn(ev); };
  fire('pointerdown', 100, 100, toy);
  fire('pointerup', 700, 800, pill);
  fire('click', 700, 800, pill);
  assert.deepEqual(got, [['toy', 'pointerdown'], ['toy', 'pointerup'], ['toy', 'click']]);
  got.length = 0;
  fire('click', 700, 800, pill);
  assert.deepEqual(got, [['pill', 'click']], 'after the click the next press is mapped by its own spot again');
});

test('the keyboard is never remapped: Enter or Space on a focused button sends a click with no position, and it must reach that button, not whatever is drawn at the corner', () => {
  const r = rig({ width: 1440, height: 900 });
  r.fire();
  const doc = r.env.sandbox.document;
  doc.elementFromPoint = () => node();
  const key = { ...tap('click', 0, 0, node()), detail: 0 };
  for (const fn of doc.heard.click ?? []) fn(key);
  assert.equal(key.prevented + key.stopped, 0, 'a click with detail 0 comes from the keyboard and is left alone');
  const mouse = { ...tap('click', 0, 0, node()), detail: 1 };
  for (const fn of doc.heard.click ?? []) fn(mouse);
  assert.equal(mouse.prevented + mouse.stopped, 2, 'a real click is still remapped');
});

test('tap remap never loops or runs without the bend: the copy it sends is skipped by the handler, and with no support nothing is listened to twice', () => {
  const off = rig({ supported: false });
  const probe = node();
  off.env.sandbox.document.elementFromPoint = () => probe;
  const ev = tap('click', 10, 10, node());
  for (const fn of off.env.sandbox.document.heard.click ?? []) fn(ev);
  assert.equal(ev.prevented + ev.stopped, 0, 'flat page: no remap');
  const on = rig({ width: 1440, height: 900 });
  on.fire();
  const doc = on.env.sandbox.document;
  const there = node();
  const seen = [];
  there.dispatchEvent = (copy) => { seen.push(copy); for (const fn of doc.heard.click ?? []) fn(copy); return true; };
  doc.elementFromPoint = () => there;
  const real = { ...tap('click', 100, 100, node()), detail: 1 };
  for (const fn of doc.heard.click ?? []) fn(real);
  assert.equal(seen.length, 1, 'the copy is sent once and the handler skips it when it comes round again');
});

test('a touch tap can arrive as a click with detail 0: after a press it is still remapped, so a tap near the top edge reaches the drawn Nokia, not the bubble under the layout spot', () => {
  const r = rig({ width: 375, height: 812 });
  r.fire();
  const doc = r.env.sandbox.document;
  const nokia = node();
  const bubble = node();
  const got = [];
  nokia.dispatchEvent = (ev) => { got.push(['nokia', ev.type]); return true; };
  bubble.dispatchEvent = (ev) => { got.push(['bubble', ev.type]); return true; };
  doc.elementFromPoint = () => nokia;
  for (const fn of doc.heard.pointerdown ?? []) fn({ ...tap('pointerdown', 340, 30, bubble), detail: 0 });
  for (const fn of doc.heard.click ?? []) fn({ ...tap('click', 340, 30, bubble), detail: 0 });
  assert.deepEqual(got, [['nokia', 'pointerdown'], ['nokia', 'click']]);
});

test('the warp layer never takes a tap: nothing in the css ever gives the glass pointer events, and the remap works on the page underneath', async () => {
  const { css } = await import('./source.mjs');
  assert.doesNotMatch(css, /\.crt[^{]*\{[^}]*pointer-events:(?!none)/, 'the glass is never switched to take presses');
  assert.match(css, /\.crt\{position:fixed;inset:0;z-index:20;pointer-events:none;background:/);
});

test('the strength in the script is the one the model above uses, so the formula cannot drift: 18 at 375 growing to 48 at 1440 and no further', () => {
  for (const width of [320, 375, 600, 768, 1024, 1440, 1920, 2560]) {
    const r = rig({ width, height: 900 });
    r.fire();
    assert.equal(r.scaleEl.attrs.scale, scaleFor(width), `${width}px`);
  }
  assert.deepEqual([375, 1440, 2560].map(scaleFor), [18, 48, 48]);
});

test('Enter in the email box posts once: the keyboard click is left alone and the one submit reaches the faked API a single time, with the bend on', async () => {
  const { flush } = await import('./boot.mjs');
  const calls = [];
  const glass = node({ getBoundingClientRect: () => ({ left: 0, top: 0, width: 1440, height: 900 }) });
  let fire = () => {};
  const env = boot({
    fetch: async (url, init) => { calls.push([url, init.method]); return { ok: true, json: async () => ({ message: 'saved' }) }; },
    pieces: { '.crt': glass, '#barrel feImage': node({ setAttribute() {} }), '#barrel feDisplacementMap': node({ setAttribute() {} }) },
    extra: { CSS: { supports: () => true }, ResizeObserver: class { constructor(f) { fire = f; } observe() {} } },
  });
  fire();
  const doc = env.sandbox.document;
  doc.elementFromPoint = () => node();
  const click = { ...tap('click', 0, 0, node()), detail: 0 };
  for (const fn of doc.heard.click ?? []) fn(click);
  assert.equal(click.prevented + click.stopped, 0, 'the click an Enter press sends is not remapped');
  env.form.fire('submit');
  await flush();
  assert.deepEqual(calls, [['/api/waitlist', 'POST']], 'one post');
});

test('the middle stays flat so scrolling text never swims: the map itself moves the picture under 1px at 1440 and 375 for everything within 0.62 of the radius, and only ramps toward the corners', () => {
  for (const [w, h] of [[1440, 900], [375, 812]]) {
    const s = scaleFor(w);
    let worst = 0;
    for (let j = 0; j < map.h; j++) for (let i = 0; i < map.w; i++) {
      const nx = (i + 0.5) / map.w * 2 - 1, ny = (j + 0.5) / map.h * 2 - 1;
      if (Math.hypot(nx, ny) / Math.SQRT2 > 0.62) continue;
      worst = Math.max(worst, Math.abs(s * (chan(i, j, 0) / 255 - 0.5)), Math.abs(s * (chan(i, j, 1) / 255 - 0.5)));
    }
    assert.ok(worst < 1, `${w}x${h}: the centre moves ${worst.toFixed(2)}px`);
    assert.ok(Math.hypot(...shift(w * 0.02, h * 0.02, w, h, s)) > (w < 500 ? 9 : 25), `${w}: the corners still bow`);
  }
});

test('nothing in the glass moves: no animation, transition or keyframes on the glass or its scanlines, so there is no flicker, roll, pulse or moving glare', async () => {
  const { css } = await import('./source.mjs');
  const { rulesIn } = await import('./css.mjs');
  for (const r of rulesIn(css).filter((r) => r.sels.some((s) => /(^|[ .])crt($|[ .:\[])/.test(s) && !/crt-boot/.test(s)))) {
    assert.equal(Object.keys(r.decls).filter((k) => /animation|transition/.test(k)).length, 0, `${r.sels.join()} does not move`);
  }
  assert.doesNotMatch(css, /@keyframes [\w-]*(flicker|roll|scan|crt|glare|pulse)/i);
});

test('with reduced motion the bend is off: no warp class, no filter size, no tap remap, so taps go straight through, and the static scanlines stay', async () => {
  const { css } = await import('./source.mjs');
  const calm = rig({ motion: false });
  assert.equal(calm.watched.length, 0, 'no observer: the glass is never measured');
  assert.equal(calm.env.docEl.classList.contains('warp'), false, 'a flat page');
  const doc = calm.env.sandbox.document;
  doc.elementFromPoint = () => node();
  const ev = { ...tap('click', 40, 40, node()), detail: 1 };
  for (const fn of doc.heard.click ?? []) fn(ev);
  assert.equal(ev.prevented + ev.stopped, 0, 'a tap is left alone');
  assert.match(css, /\.crt\{[^}]*repeating-linear-gradient/, 'static scanlines stay');
});

test('the drawn spot always wins: a sticker drawn over a taskbar button gets the tap, and the button under the layout spot does not', () => {
  const r = rig({ width: 1440, height: 900 });
  r.fire();
  const doc = r.env.sandbox.document;
  const button = node({ closest: () => button });
  const sticker = node({ closest: () => null });
  const got = [];
  sticker.dispatchEvent = (ev) => { got.push(ev.type); return true; };
  button.dispatchEvent = () => { got.push('button'); return true; };
  doc.elementFromPoint = () => sticker;
  const click = { ...tap('click', 100, 860, button), detail: 1 };
  for (const fn of doc.heard.click ?? []) fn(click);
  assert.equal(click.prevented + click.stopped, 2, 'the native click that landed on the button is stopped');
  assert.deepEqual(got, ['click'], 'only the sticker receives the tap');
});

test('the flat middle is never redirected: a tap at 60 percent across and 40 percent down reaches what is under the finger, and a drag reads the bend where the finger is near a corner', () => {
  const r = rig({ width: 1440, height: 900 });
  r.fire();
  const doc = r.env.sandbox.document;
  const target = node();
  const other = node();
  doc.elementFromPoint = (x, y) => (Math.hypot(x - 864, y - 360) < 0.01 ? target : other);
  const click = { ...tap('click', 864, 360, target), detail: 1 };
  for (const fn of doc.heard.click ?? []) fn(click);
  assert.equal(click.prevented + click.stopped, 0, 'the middle is left alone');
  const edge = { ...tap('click', 1400, 880, target), detail: 1 };
  for (const fn of doc.heard.click ?? []) fn(edge);
  assert.equal(edge.prevented + edge.stopped, 2, 'near a corner it is remapped');
});

test('a toy drag near a corner is measured on the bent page: the toy moves by the mapped distance, not the raw one', () => {
  const style = {};
  const toy = node({
    style: { getPropertyValue: (k) => style[k] ?? '', setProperty: (k, v) => { style[k] = v; } },
    getBoundingClientRect: () => ({ left: 1000, right: 1044, top: 600, bottom: 644, width: 44, height: 44 }),
    closest: () => ({ getBoundingClientRect: () => ({ top: 0, bottom: 900 }) }),
    setPointerCapture() {}, removeEventListener() {}, getAnimations: () => [],
  });
  const glass = node({ getBoundingClientRect: () => ({ left: 0, top: 0, width: 1440, height: 900 }) });
  let fire = () => {};
  boot({
    lists: { 'svg.float': [toy] },
    pieces: { '.crt': glass, '#barrel feImage': node({ setAttribute() {} }), '#barrel feDisplacementMap': node({ setAttribute() {} }) },
    extra: { CSS: { supports: () => true }, ResizeObserver: class { constructor(f) { fire = f; } observe() {} } },
  });
  fire();
  toy.fire('pointerdown', { button: 0, pointerId: 1, clientX: 1380, clientY: 860 });
  toy.fire('pointermove', { pointerId: 1, clientX: 1400, clientY: 880 });
  const dx = parseFloat(style['--dx']);
  assert.ok(Math.abs(dx - 20) > 0.3, `the move is ${dx}px, not the raw 20`);
});

test('a press that never got a release does not capture the next one: a new pointerdown is always placed by its own drawn spot', () => {
  const r = rig({ width: 1440, height: 900 });
  r.fire();
  const doc = r.env.sandbox.document;
  const first = node();
  const second = node();
  const got = [];
  first.dispatchEvent = (ev) => { got.push(['first', ev.type]); return true; };
  second.dispatchEvent = (ev) => { got.push(['second', ev.type]); return true; };
  const down = (over) => { doc.elementFromPoint = () => over; for (const fn of doc.heard.pointerdown ?? []) fn({ ...tap('pointerdown', 100, 100, node()), detail: 1 }); };
  down(first);
  down(second);
  doc.elementFromPoint = () => node();
  for (const fn of doc.heard.pointerup ?? []) fn({ ...tap('pointerup', 100, 100, node()), detail: 1 });
  assert.deepEqual(got, [['first', 'pointerdown'], ['second', 'pointerdown'], ['second', 'pointerup']], 'the release goes to the second press, not the stale first one')
});

test('a right-click leaves no stale press behind: Enter in the email box after it still submits, and a cancelled press is forgotten too', () => {
  const r = rig({ width: 1440, height: 900 });
  r.fire();
  const doc = r.env.sandbox.document;
  const input = node();
  const other = node();
  const got = [];
  other.dispatchEvent = (ev) => { got.push(ev.type); return true; };
  doc.elementFromPoint = () => other;
  const press = (type, button) => { const ev = { ...tap(type, 100, 100, input), button, detail: 1 }; for (const fn of doc.heard[type] ?? []) fn(ev); return ev; };
  const right = press('pointerdown', 2);
  assert.equal(right.prevented + right.stopped, 0, 'a right-click press is never remapped or remembered');
  const key = { ...tap('click', 0, 0, input), detail: 0 };
  for (const fn of doc.heard.click ?? []) fn(key);
  assert.equal(key.prevented + key.stopped, 0, 'Enter after a right-click reaches the input it was typed in');
  press('pointerdown', 0);
  for (const fn of doc.heard.pointercancel ?? []) fn({ ...tap('pointercancel', 0, 0, input) });
  const late = { ...tap('click', 0, 0, input), detail: 0 };
  for (const fn of doc.heard.click ?? []) fn(late);
  assert.equal(late.prevented + late.stopped, 0, 'a cancelled press does not capture a later keyboard click');
  press('pointerdown', 0);
  for (const fn of doc.heard.keydown ?? []) fn({ ...tap('keydown', 0, 0, input), key: 'Enter' });
  const typed = { ...tap('click', 0, 0, input), detail: 0 };
  for (const fn of doc.heard.click ?? []) fn(typed);
  assert.equal(typed.prevented + typed.stopped, 0, 'a key press forgets any earlier press, so Enter is a real keyboard click');
  assert.deepEqual(got, ['pointerdown', 'pointerdown'], 'only the two primary presses were sent on');
});

test('a press ended with the middle or right button is never remapped, on the release and the click too, and a context menu forgets the press', () => {
  const r = rig({ width: 1440, height: 900 });
  r.fire();
  const doc = r.env.sandbox.document;
  doc.elementFromPoint = () => node();
  for (const type of ['pointerup', 'click']) for (const button of [1, 2]) {
    const ev = { ...tap(type, 100, 100, node()), button, detail: 1 };
    for (const fn of doc.heard[type] ?? []) fn(ev);
    assert.equal(ev.prevented + ev.stopped, 0, `${type} with button ${button} is left alone`);
  }
  const input = node();
  const down = { ...tap('pointerdown', 100, 100, input), detail: 1 };
  doc.elementFromPoint = () => node();
  for (const fn of doc.heard.pointerdown ?? []) fn(down);
  for (const fn of doc.heard.contextmenu ?? []) fn({ ...tap('contextmenu', 100, 100, input) });
  const key = { ...tap('click', 0, 0, input), detail: 0 };
  for (const fn of doc.heard.click ?? []) fn(key);
  assert.equal(key.prevented + key.stopped, 0, 'after a context menu, Enter is a plain keyboard click');
});

test('a tap that wobbles a few pixels still ends on what was pressed, even if a bobbing piece moved a control under it', () => {
  const r = rig({ width: 1440, height: 900 });
  r.fire();
  const doc = r.env.sandbox.document;
  const piece = node();
  const behind = node();
  const got = [];
  piece.dispatchEvent = (ev) => { got.push(['piece', ev.type]); return true; };
  behind.dispatchEvent = (ev) => { got.push(['behind', ev.type]); return true; };
  const fire = (type, x, over) => { doc.elementFromPoint = () => over; const ev = { ...tap(type, x, 100, node()), detail: 1 }; for (const fn of doc.heard[type] ?? []) fn(ev); };
  fire('pointerdown', 100, piece);
  fire('pointerup', 103, behind);
  fire('click', 103, behind);
  assert.deepEqual(got, [['piece', 'pointerdown'], ['piece', 'pointerup'], ['piece', 'click']]);
});

test('a press that began on a form control follows the browser: let go outside the box it was pressed in, even by 6px, and the control never gets the release or the click, which goes to the closest common ancestor', () => {
  const r = rig({ width: 1440, height: 900 });
  r.fire();
  const doc = r.env.sandbox.document;
  const form = node();
  const row = node({ parentElement: form });
  const pill = node({ parentElement: row, closest: (s) => (/^button/.test(s) ? pill : null), getBoundingClientRect: () => ({ left: 690, top: 440, right: 710, bottom: 460 }) });
  const near = node({ parentElement: row });
  const away = node({ parentElement: null });
  row.contains = (n) => [row, pill, near].includes(n);
  form.contains = (n) => n === form || row.contains(n);
  const got = [];
  for (const [name, el] of [['pill', pill], ['near', near], ['row', row], ['form', form], ['away', away]]) el.dispatchEvent = (ev) => { got.push([name, ev.type]); return true; };
  const fire = (type, x, over) => { doc.elementFromPoint = () => over; const ev = { ...tap(type, x, 450, node()), detail: 1 }; for (const fn of doc.heard[type] ?? []) fn(ev); };
  fire('pointerdown', 693, pill);
  fire('pointerup', 716, near);
  fire('click', 716, near);
  assert.deepEqual(got, [['pill', 'pointerdown'], ['near', 'pointerup'], ['row', 'click']], 'released 6px outside: no click on the pill');
  got.length = 0;
  fire('pointerdown', 693, pill);
  fire('pointerup', 707, near);
  fire('click', 707, near);
  assert.deepEqual(got, [['pill', 'pointerdown'], ['pill', 'pointerup'], ['pill', 'click']], 'released inside the box it was pressed in, even if a bobbing piece is under it: still a click');
  got.length = 0;
  fire('pointerdown', 693, pill);
  fire('pointerup', 900, away);
  fire('click', 900, away);
  assert.deepEqual(got, [['pill', 'pointerdown'], ['away', 'pointerup']], 'with no common ancestor at all the click goes nowhere');
});

test('a click with no pointer type is the screen reader or the keyboard: it is never remapped, even after a touch drag left a press behind, and it forgets that press', () => {
  const r = rig({ width: 1440, height: 900 });
  r.fire();
  const doc = r.env.sandbox.document;
  const peak = node();
  const pill = node();
  doc.elementFromPoint = () => peak;
  for (const fn of doc.heard.pointerdown ?? []) fn({ ...tap('pointerdown', 100, 100, peak), pointerType: 'touch', detail: 1 });
  doc.elementFromPoint = () => peak;
  const at = { ...tap('click', 700, 450, pill), pointerType: '', detail: 0 };
  for (const fn of doc.heard.click ?? []) fn(at);
  assert.equal(at.prevented + at.stopped, 0, 'it reaches the pill it was sent to');
  const later = { ...tap('click', 0, 0, pill), pointerType: 'touch', detail: 0 };
  for (const fn of doc.heard.click ?? []) fn(later);
  assert.equal(later.prevented + later.stopped, 0, 'and the old press is gone');
});

test('the saved box decides on all four edges, in the bent space the page is hit-tested in: a release a pixel outside any edge is not a click on the control, a pixel inside is', () => {
  const r = rig({ width: 1440, height: 900 });
  r.fire();
  const doc = r.env.sandbox.document;
  const pill = node({ closest: (s) => (/^button/.test(s) ? pill : null), getBoundingClientRect: () => ({ left: 600, top: 400, right: 700, bottom: 440 }) });
  const other = node();
  const got = [];
  pill.dispatchEvent = (ev) => { got.push(ev.type); return true; };
  other.dispatchEvent = () => true;
  const press = () => { doc.elementFromPoint = () => pill; for (const fn of doc.heard.pointerdown ?? []) fn({ ...tap('pointerdown', 650, 420, node()), detail: 1 }); };
  const release = (x, y) => { got.length = 0; doc.elementFromPoint = () => other; for (const fn of doc.heard.pointerup ?? []) fn({ ...tap('pointerup', x, y, node()), detail: 1 }); return got.slice(); };
  for (const [x, y, expected, label] of [[601, 420, ['pointerup'], 'just inside left'], [599, 420, [], 'just outside left'], [699, 420, ['pointerup'], 'just inside right'], [701, 420, [], 'just outside right'], [650, 401, ['pointerup'], 'just inside top'], [650, 399, [], 'just outside top'], [650, 439, ['pointerup'], 'just inside bottom'], [650, 441, [], 'just outside bottom']]) {
    press();
    assert.deepEqual(release(x, y), expected, label);
    for (const fn of doc.heard.click ?? []) fn({ ...tap('click', x, y, node()), detail: 1 });
  }
});

const fakeEl = ({ tag = 'button', classes = [], role = null }) => {
  const parts = (sel) => sel.split(',').map((p) => p.trim());
  const hit = (p) => (p.startsWith('.') ? classes.includes(p.slice(1)) : p.startsWith('[role=') ? role === p.slice(6, -1) : p.includes('.') ? p.startsWith(tag) && classes.includes(p.split('.')[1]) : p === tag);
  const el = node({ closest: (sel) => (parts(sel).some(hit) ? el : null), getBoundingClientRect: () => ({ left: 100, top: 800, right: 200, bottom: 840 }) });
  return el;
};

test('every draggable piece keeps its press wherever it is let go, and every other control, a link included, is not clicked when the press slides far off it', () => {
  const kinds = [
    ['the Nokia', { classes: ['nokia'] }, true],
    ['the matterhorn', { classes: ['mountain'] }, true],
    ['a floating svg toy', { tag: 'svg', classes: ['toy', 'float'], role: 'button' }, true],
    ['a clipping', { classes: ['stick'] }, true],
    ['a canvas toy', { tag: 'canvas', role: 'button' }, true],
    ['the Start button', { classes: ['start'] }, false],
    ['a plain button', {}, false],
    ['a link', { tag: 'a' }, false],
    ['a role button', { tag: 'div', role: 'button' }, false],
    ['a summary', { tag: 'summary' }, false],
    ['a text box', { tag: 'input' }, false],
    ['a text area', { tag: 'textarea' }, false],
    ['a select', { tag: 'select' }, false],
  ];
  for (const [name, spec, draggable] of kinds) {
    const r = rig({ width: 1440, height: 900 });
    r.fire();
    const doc = r.env.sandbox.document;
    const piece = fakeEl(spec);
    const away = node();
    const got = [];
    piece.dispatchEvent = (ev) => { got.push(ev.type); return true; };
    away.dispatchEvent = () => true;
    const fire = (type, x, y, over) => { doc.elementFromPoint = () => over; for (const fn of doc.heard[type] ?? []) fn({ ...tap(type, x, y, node()), detail: 1 }); };
    fire('pointerdown', 150, 820, piece);
    fire('pointerup', 600, 400, away);
    fire('click', 600, 400, away);
    assert.deepEqual(got, draggable ? ['pointerdown', 'pointerup', 'click'] : ['pointerdown'], name);
  }
});

test('the saved box is compared to the bent release point, not the raw one: near a corner a release is inside only when the page maps it inside', () => {
  const r = rig({ width: 1440, height: 900 });
  r.fire();
  const doc = r.env.sandbox.document;
  const mapped = makeDrawnAt({ width: 1440, height: 900, scale: 48 });
  const [rawX, rawY] = [1380, 80];
  const [lx, ly] = mapped(rawX, rawY);
  assert.ok(Math.hypot(lx - rawX, ly - rawY) > 8, 'the bend really moves this spot');
  const pill = node({ closest: (s) => (/^button/.test(s) ? pill : null), getBoundingClientRect: () => ({ left: lx - 3, top: ly - 3, right: lx + 3, bottom: ly + 3 }) });
  const other = node();
  const got = [];
  pill.dispatchEvent = (ev) => { got.push(ev.type); return true; };
  other.dispatchEvent = () => true;
  const sendUp = (x, y) => { got.length = 0; doc.elementFromPoint = () => other; for (const fn of doc.heard.pointerup ?? []) fn({ ...tap('pointerup', x, y, node()), detail: 1 }); return got.slice(); };
  doc.elementFromPoint = () => pill;
  for (const fn of doc.heard.pointerdown ?? []) fn({ ...tap('pointerdown', rawX, rawY, node()), detail: 1 });
  assert.deepEqual(sendUp(rawX, rawY), ['pointerup'], 'the raw spot maps inside the box');
  for (const fn of doc.heard.click ?? []) fn({ ...tap('click', rawX, rawY, node()), detail: 1 });
  doc.elementFromPoint = () => pill;
  for (const fn of doc.heard.pointerdown ?? []) fn({ ...tap('pointerdown', rawX, rawY, node()), detail: 1 });
  assert.deepEqual(sendUp(lx, ly), [], 'the layout spot itself, read as raw, maps outside');
});

test('a wheel scroll while a button is held forgets the press, so the release over its old box does not press it', () => {
  const r = rig({ width: 1440, height: 900 });
  r.fire();
  const doc = r.env.sandbox.document;
  const button = node();
  const other = node();
  const got = [];
  button.dispatchEvent = (ev) => { got.push(ev.type); return true; };
  other.dispatchEvent = () => true;
  doc.elementFromPoint = () => button;
  for (const fn of doc.heard.pointerdown ?? []) fn({ ...tap('pointerdown', 100, 100, other), detail: 1 });
  for (const fn of doc.heard.wheel ?? []) fn({});
  doc.elementFromPoint = () => other;
  for (const type of ['pointerup', 'click']) for (const fn of doc.heard[type] ?? []) fn({ ...tap(type, 100, 100, other), detail: 1 });
  assert.deepEqual(got, ['pointerdown'], 'after the wheel the release and click are not sent to the button');
});

test('reduced motion switched on after the page loaded turns the bend and the tap remap off at once, with no reload', () => {
  const r = rig();
  r.fire();
  const doc = r.env.sandbox.document;
  assert.ok(r.env.docEl.classList.on.has('warp'));
  const change = r.env.media.find((m) => m.type === 'change' && m.q.endsWith('reduce)'));
  assert.ok(change, 'the script listens for the preference to change');
  change.query.matches = true;
  change.fn();
  assert.equal(r.env.docEl.classList.on.has('warp'), false, 'the glass is flat again');
  const other = node();
  let asked = 0;
  doc.elementFromPoint = () => { asked++; return other; };
  const down = { ...tap('pointerdown', 100, 100, node()), detail: 1 };
  for (const fn of doc.heard.pointerdown ?? []) fn(down);
  assert.equal(asked + down.prevented + down.stopped, 0, 'a press is no longer remapped');
});

test('a press that a wheel, a key or a context menu dropped never turns into a click on whatever is under the pointer at release, so letting go over the join pill after one of them posts nothing', () => {
  const r = rig({ width: 1440, height: 900 });
  r.fire();
  const doc = r.env.sandbox.document;
  for (const clear of ['wheel', 'keydown', 'contextmenu']) {
    const start = node();
    const join = node();
    const common = node();
    const got = [];
    join.dispatchEvent = (ev) => { got.push(ev.type); return true; };
    start.dispatchEvent = () => true;
    start.contains = () => false;
    join.contains = () => false;
    join.parentElement = common;
    common.contains = () => true;
    join.closest = (q) => (q.includes('button') ? join : null);
    join.getBoundingClientRect = () => ({ left: 0, top: 0, right: 200, bottom: 200 });
    start.closest = () => null;
    doc.elementFromPoint = () => start;
    for (const fn of doc.heard.pointerdown ?? []) fn({ ...tap('pointerdown', 100, 100, start), detail: 1 });
    for (const fn of doc.heard[clear] ?? []) fn({});
    doc.elementFromPoint = () => join;
    for (const fn of doc.heard.pointerup ?? []) fn({ ...tap('pointerup', 100, 100, join), detail: 1 });
    for (const fn of doc.heard.click ?? []) fn({ ...tap('click', 100, 100, common), detail: 1 });
    assert.equal(got.includes('click'), false, `${clear}: no click reaches the join pill`);
    doc.elementFromPoint = () => join;
    for (const fn of doc.heard.pointerdown ?? []) fn({ ...tap('pointerdown', 100, 100, common), detail: 1 });
    for (const fn of doc.heard.click ?? []) fn({ ...tap('click', 100, 100, common), detail: 1 });
    assert.ok(got.includes('click'), `${clear}: the next real press and click on the pill still works`);
  }
});

test('reduced motion after load also stops the glass from sizing itself again: a later resize keeps the page flat and the press unmapped', () => {
  const r = rig();
  r.fire();
  const change = r.env.media.find((m) => m.type === 'change' && m.q.endsWith('reduce)'));
  change.query.matches = true;
  change.fn();
  r.fire();
  assert.equal(r.env.docEl.classList.on.has('warp'), false, 'the resize does not bring the bend back');
  const doc = r.env.sandbox.document;
  let asked = 0;
  doc.elementFromPoint = () => { asked++; return node(); };
  for (const fn of doc.heard.pointerdown ?? []) fn({ ...tap('pointerdown', 100, 100, node()), detail: 1 });
  assert.equal(asked, 0, 'a press is still not remapped');
});

test('a phone scroll that cancels a press never swallows the next real tap: the join pill drawn near the glass edge still gets its click', () => {
  const [w, h] = [375, 812];
  const r = rig({ width: w, height: h });
  r.fire();
  const s = scaleFor(w);
  const doc = r.env.sandbox.document;
  const [sx, sy] = [w * 0.05, h * 0.94];
  let px = sx, py = sy;
  for (let i = 0; i < 20; i++) { const [dx, dy] = shift(px, py, w, h, s); px = sx - dx; py = sy - dy; }
  const join = node();
  const got = [];
  join.heard = {};
  join.dispatchEvent = (ev) => { got.push(ev.type); return true; };
  doc.elementFromPoint = (x, y) => (Math.hypot(x - sx, y - sy) <= 0.6 ? join : null);
  for (const fn of doc.heard.pointerdown ?? []) fn(tap('pointerdown', px, py, node()));
  for (const fn of doc.heard.pointercancel ?? []) fn({});
  got.length = 0;
  for (const type of ['pointerdown', 'pointerup', 'click']) for (const fn of doc.heard[type] ?? []) fn(tap(type, px, py, node()));
  assert.deepEqual(got, ['pointerdown', 'pointerup', 'click'], 'the fresh tap reaches the join pill, click included');
});
