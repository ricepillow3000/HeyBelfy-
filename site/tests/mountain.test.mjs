import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, css, js, motion } from './source.mjs';
import { declared, anim, keyframes, rulesIn } from './css.mjs';
import { resolve, ratio } from './colour.mjs';
import { boot, node } from './boot.mjs';
import { createSound, table } from '../sound.js';
import { FakeCtx, Osc, Buf, memory } from './fake-audio.mjs';

const sheet = html.match(/<div class="sheet">[\s\S]*?<\/div>/)?.[0] ?? '';
const peak = html.match(/<symbol id="peak"[\s\S]*?<\/symbol>/)?.[0] ?? '';

test('John 2026-12-23: the matterhorn is a real labelled button and a stamp in the stickers window, so it shows on phones too, and its flag stands out from the stamp', () => {
  assert.match(sheet, /<button class="mountain" type="button" aria-pressed="false" title="matterhorn" aria-label="matterhorn: a mountain you can move\. press it to plant a flag"/);
  const flag = sheet.match(/<g class="flag"[\s\S]*?<path [^>]*fill="(#[0-9A-F]{6})"/);
  assert.ok(flag, 'a flag on a pole');
  const stamp = declared('.mountain')['--stamp'];
  const seen = ratio(resolve(flag[1]), resolve(stamp));
  assert.ok(seen >= 1.5, `the flag is ${flag[1]} on a ${stamp} stamp, ${seen.toFixed(2)} to 1`);
  assert.equal((sheet.match(/class="puff"/g) || []).length, 3, 'three snow puffs');
  assert.notEqual(declared('.mountain').display, 'none');
  assert.equal(declared('.mountain')['touch-action'], 'none', 'a finger can drag it without scrolling the page');
});

test('John 2026-12-23: the peak is flat pixel art in the cozy blues: a white snowy top, dithered shading, no gradients', () => {
  assert.ok(peak);
  const fills = new Set([...peak.matchAll(/fill="#([0-9A-F]{6})"/g)].map((m) => m[1].toLowerCase()));
  assert.deepEqual([...fills].sort(), ['2d3160', '4a5594', '5f6dae', '8c97c9', 'ffffff']);
  assert.match(peak, /shape-rendering="crispEdges"/);
  assert.doesNotMatch(peak, /gradient|filter|<circle/);
  assert.match(html, /<svg[^>]*class="peak"[^>]*>[\s\S]*?<use href="#peak"/);
});

test('it has its own motion, all with motion on: a gentle wobble while held, snow puffs when dropped, a flag that waves slowly', () => {
  const wobble = anim('.mountain.lifted');
  assert.deepEqual([wobble.name, wobble.infinite], ['wobble', false], 'three wobbles and it stops, nothing loops forever');
  assert.ok(wobble.ms >= 600, 'a slow wobble, never a buzz');
  assert.ok(keyframes('wobble').every((f) => !/opacity|background|color/.test(Object.keys(f.decls).join())), 'no flashing');
  const puff = anim('.dropped .puff');
  assert.equal(puff.name, 'puff');
  assert.equal(puff.infinite, false);
  const wave = anim('.planted .flag');
  assert.deepEqual([wave.name, wave.infinite], ['wave-flag', false], 'a few waves, then it rests');
  assert.ok(wave.ms >= 2000, 'the flag waves slowly');
  for (const sel of ['.mountain.lifted', '.dropped .puff', '.planted .flag']) {
    assert.ok(!rulesIn(css.replace(motion, '')).some((r) => r.sels.includes(sel) && r.decls.animation), `${sel} moves only with motion on`);
  }
});

test('reduced motion still shows the end states: the flag is there once planted, puffs only exist while they play', () => {
  assert.equal(declared('.flag').display, 'none');
  assert.equal(declared('.planted .flag').display, 'block');
  assert.equal(declared('.puff').opacity, '0');
});

const mountainBoot = (extra = {}) => {
  const style = {};
  const mountain = node({
    moved: false,
    style: { getPropertyValue: (k) => style[k] ?? '', setProperty: (k, v) => { style[k] = v; } },
    getAnimations: () => [],
    getBoundingClientRect: () => {
      const [dx, dy] = [parseFloat(style['--dx']) || 0, parseFloat(style['--dy']) || 0];
      return { left: 100 + dx, right: 180 + dx, top: 200 + dy, bottom: 290 + dy };
    },
    closest: (sel) => (sel === '.hero, .tile-body' ? { getBoundingClientRect: () => ({ left: 0, right: 1440, top: 0, bottom: 800 }) } : null),
    setPointerCapture() {},
    removeEventListener(type, fn) { this.heard[type] = (this.heard[type] ?? []).filter((f) => f !== fn); },
    ...extra,
  });
  const attrs = {};
  mountain.setAttribute = (k, v) => { attrs[k] = String(v); };
  const env = boot({ pieces: { '.mountain': mountain } });
  return { env, mountain, style, attrs };
};

test('pressing the mountain plants the flag; planting is one way, so pressing again leaves it, and nothing is saved', () => {
  const m = mountainBoot();
  m.mountain.fire('click');
  assert.equal(m.mountain.classList.contains('planted'), true);
  assert.equal(m.attrs['aria-pressed'], 'true');
  assert.deepEqual(m.env.storage, {});
  m.mountain.fire('click');
  assert.equal(m.mountain.classList.contains('planted'), true, 'a found flag stays up');
  assert.equal(m.attrs['aria-pressed'], 'true');
});

test('a click that ends a drag plants nothing, and typing the word plants nothing either', () => {
  const m = mountainBoot({ moved: true });
  m.mountain.fire('click');
  assert.equal(m.mountain.classList.contains('planted'), false);
  const t = mountainBoot();
  for (const key of 'matterhorn') t.env.windowEvents.keydown[0]({ key, target: {} });
  assert.equal(t.mountain.classList.contains('planted'), false);
});

test('arrow keys move it, one step at a time, and never off the top of its window or off the screen', () => {
  const m = mountainBoot();
  const key = (k) => { let stopped = false; m.mountain.fire('keydown', { key: k, preventDefault() { stopped = true; } }); return stopped; };
  assert.equal(key('ArrowRight'), true);
  assert.equal(m.style['--dx'], '16px');
  key('ArrowDown');
  assert.equal(m.style['--dy'], '16px');
  key('ArrowLeft');
  key('ArrowLeft');
  assert.equal(m.style['--dx'], '-16px');
  assert.equal(key('Tab'), false, 'other keys are left alone');
  for (let i = 0; i < 40; i++) key('ArrowUp');
  assert.equal(m.style['--dy'], '-200px', 'stops at the top of its window');
  for (let i = 0; i < 200; i++) key('ArrowRight');
  assert.equal(m.style['--dx'], '1260px', 'stops at the screen edge');
});

test('a finger drags it too, and only a finger or mouse that really moved counts as a drag that drops snow', () => {
  const m = mountainBoot();
  const down = { pointerType: 'touch', button: 0, pointerId: 1, clientX: 140, clientY: 240 };
  m.mountain.fire('pointerdown', down);
  assert.equal(m.mountain.classList.contains('lifted'), true);
  m.mountain.fire('pointermove', { ...down, clientX: 190, clientY: 300 });
  assert.equal(m.style['--dx'], '50px');
  assert.equal(m.style['--dy'], '60px');
  assert.equal(m.mountain.moved, true);
  m.mountain.fire('pointerup', down);
  assert.equal(m.mountain.classList.contains('lifted'), false);
});

const ctx = () => {
  const made = [];
  const engine = createSound(class extends FakeCtx { constructor() { super(); made.push(this); } }, memory());
  engine.unlock();
  return { engine, ctx: made[0] };
};

test('the mountain has three sounds of its own, made with WebAudio and no audio files: whoosh, yodel, jingle', () => {
  assert.doesNotMatch(html + css + js, /\.(mp3|wav|ogg)\b/);
  for (const [name, minOsc] of [['whoosh', 0], ['yodel', 5], ['jingle', 4]]) {
    const { engine, ctx: c } = ctx();
    const before = c.nodes.length;
    engine[name]();
    const nodes = c.nodes.slice(before);
    assert.ok(nodes.length > 0, `${name} makes sound`);
    assert.ok(nodes.filter((n) => n instanceof Osc && !(n instanceof Buf)).length >= minOsc, `${name} has ${minOsc} notes`);
    assert.ok(nodes.every((n) => !(n instanceof Osc) || n.starts.length === 1), 'each source starts once');
  }
  const { engine, ctx: c } = ctx();
  engine.whoosh();
  assert.ok(c.nodes.some((n) => n instanceof Buf), 'the whoosh is filtered noise, like wind');
});

test('they play at the right moments: whoosh on pick up (mouse by the table, a finger from the page), yodel when a drag lets go, jingle when the flag goes up', () => {
  const row = table.find(([ev, sel, name]) => ev === 'pointerdown' && sel === '.mountain' && name === 'whoosh');
  assert.ok(row[3]({ pointerType: 'mouse', button: 0 }));
  assert.ok(row[3]({ pointerType: 'touch', button: 0 }), 'a finger whooshes too: the mountain never scrolls the page');
  assert.equal(row[3]({ pointerType: 'mouse', button: 2 }), false, 'a right click is quiet');
  const heard = [];
  const m = mountainBoot();
  m.env.sandbox.belfySound = { whoosh: () => heard.push('whoosh'), yodel: () => heard.push('yodel'), jingle: () => heard.push('jingle') };
  m.mountain.fire('pointerdown', { pointerType: 'touch', button: 0, pointerId: 2, clientX: 1, clientY: 1 });
  m.mountain.moved = true;
  m.mountain.fire('pointerup', { pointerId: 2 });
  m.mountain.moved = false;
  m.mountain.fire('click');
  assert.deepEqual(heard, [], 'the page makes no mountain sound itself: sound.js plays all three')
});

const desk = (blockers, body = { left: 0, right: 1440, top: 0, bottom: 800 }) => {
  const style = {};
  const mountain = node({
    moved: false,
    style: { getPropertyValue: (k) => style[k] ?? '', setProperty: (k, v) => { style[k] = v; } },
    getAnimations: () => [],
    getBoundingClientRect: () => {
      const [dx, dy] = [parseFloat(style['--dx']) || 0, parseFloat(style['--dy']) || 0];
      return { left: 100 + dx, right: 180 + dx, top: 200 + dy, bottom: 290 + dy, width: 80, height: 90 };
    },
    closest: (sel) => (sel === '.hero, .tile-body' ? { getBoundingClientRect: () => body } : null),
    setPointerCapture() {},
    removeEventListener() {},
  });
  mountain.setAttribute = () => {};
  const env = boot({ pieces: { '.mountain': mountain }, lists: { '.hero-copy > *, .stage, .time-machine, .hero .toy': blockers } });
  return { mountain, style, env };
};
const rect = (left, top, right, bottom) => node({ getBoundingClientRect: () => ({ left, top, right, bottom }) });
const drag = (m, ...to) => {
  m.mountain.fire('pointerdown', { pointerType: 'mouse', button: 0, pointerId: 1, clientX: 140, clientY: 240 });
  for (const [x, y] of to) m.mountain.fire('pointermove', { pointerId: 1, clientX: x, clientY: y });
  m.mountain.fire('pointerup', { pointerId: 1 });
};


test('John 2026-12-23: the matterhorn lives in the stickers window, so it can be dropped anywhere in there and never on the words of the window beside it', () => {
  const body = { left: 20, right: 400, top: 0, bottom: 800 };
  const free = desk([], body);
  drag(free, [200, 240]);
  assert.equal(free.style['--dx'], '60px', 'its own window takes it');
  const right = desk([], body);
  drag(right, [200, 240], [900, 240]);
  assert.equal(right.style['--dx'], '220px', 'it stops at the right edge of its window');
  const left = desk([], body);
  drag(left, [20, 240]);
  assert.equal(left.style['--dx'], '-80px', 'and at the left edge');
  const text = desk([rect(300, 0, 500, 800)]);
  drag(text, [200, 240], [420, 240]);
  assert.equal(text.style['--dx'], '60px', 'a jump on top of words is refused and it stays where it was');
});

test('John 2026-12-23: the matterhorn never lands on the hero words, Belfy or the time machine that took over from the toy phone, and slides along them instead of sticking', () => {
  assert.equal(js.match(/const TEXT = '([^']+)'/)[1], '.hero-copy > *, .stage, .time-machine, .hero .toy', 'the words one by one (the copy box itself has no box on a phone), Belfy and her stage, the time machine and the photo files');
  const wall = desk([rect(300, 0, 500, 150)]);
  drag(wall, [380, 120]);
  assert.equal(wall.style['--dx'], '240px', 'it slides sideways past the thing it would land on');
  assert.equal(wall.style['--dy'] ?? '0px', '0px', 'and keeps its height');
  const floor = desk([rect(0, 330, 400, 500)]);
  drag(floor, [180, 340]);
  assert.equal(floor.style['--dx'], '40px', 'the sideways part of the drop is kept');
  assert.equal(floor.style['--dy'] ?? '0px', '0px', 'the part that would land on it is dropped');
});

test('the arrow keys stop at text too', () => {
  const m = desk([rect(190, 0, 500, 800)]);
  m.mountain.fire('keydown', { key: 'ArrowRight', preventDefault() {} });
  assert.equal(m.style['--dx'] ?? '0px', '0px');
  const open = desk([rect(900, 0, 990, 800)]);
  open.mountain.fire('keydown', { key: 'ArrowRight', preventDefault() {} });
  assert.equal(open.style['--dx'], '16px');
});
