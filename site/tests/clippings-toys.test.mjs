import { test } from 'node:test';
import assert from 'node:assert/strict';
import { boot, node } from './boot.mjs';
import { js as appSource } from './source.mjs';

const PROTECT_SELECTORS = appSource.match(/const PROTECT = '([^']+)'/)[1];

const anim = (name) => ({ animationName: name, currentTime: 9, effect: { getComputedTiming: () => ({ iterations: 1 }) }, finished: new Promise(() => {}) });

test('John 2026-12-23: tapping a little Belfy squishes her, starts her act over only once it is done (2026-12-24, no jumping mid-move), and never restarts her alarm flight', () => {
  const [flight, squish, act] = ['wake', 'squish', 'nudge'].map(anim);
  const px = node({ getAnimations: () => [flight, squish, act] });
  const env = boot({});
  const click = { target: { closest: (sel) => (sel === '.belfy-px' ? px : null) }, detail: 1 };
  for (const fn of env.windowEvents.click ?? []) fn(click);
  assert.equal(squish.currentTime, 0, 'the squish starts over');
  assert.equal(act.currentTime, 9, 'she is still moving, so she keeps going');
  act.playState = 'finished';
  for (const fn of env.windowEvents.click ?? []) fn(click);
  assert.equal(act.currentTime, 0, 'she was done, so she does it again');
  assert.equal(flight.currentTime, 9, 'the flight keeps going');
});

test('a press that was a drag does not stop the next press from hopping: the moved flag is cleared by the click, so Enter hops it too', () => {
  const prop = node({ getAnimations: () => [], moved: true });
  const env = boot({});
  const click = { target: { closest: (sel) => (/\.prop/.test(sel) ? prop : null) }, detail: 1 };
  const fire = () => { for (const fn of env.windowEvents.click ?? []) fn(click); };
  fire();
  assert.equal(prop.classList.contains('hop'), false, 'the click that ends a drag does not hop it');
  assert.equal(prop.moved, false, 'and clears the flag');
  fire();
  assert.equal(prop.classList.contains('hop'), true, 'the next press hops');
});

test('John 2026-12-23: with reduced motion pressing ring the alarm brings Belfy out into a bright bedroom at once and a second press puts it back; with motion on the animation does it instead', () => {
  for (const [motion, expected] of [[false, [true, false]], [true, [false, false]]]) {
    const scene = node({ getAnimations: () => [] });
    const button = node();
    const bubble = node({ getAnimations: () => [] });
    boot({ motion, pieces: { '.ring-scene': scene, '.ring-btn': button, '.win-logo': bubble } });
    button.fire('click', {});
    const first = scene.classList.contains('woke');
    button.fire('click', {});
    assert.deepEqual([first, scene.classList.contains('woke')], expected, `motion ${motion}`);
  }
});

test('John 2026-12-23, with the time machine in place of the phone: a clipping dropped on the words is moved to the nearest free spot, and it keeps clear of the letter, the byline, headings, inputs, pills, the see the alarm link and the made by strip', async () => {
  const { js } = await import('./source.mjs');
  const protect = js.match(/const PROTECT = '([^']+)'/)[1];
  for (const sel of ['.win-founder', 'div.letter', '.byline', 'h1', 'h2', 'input', 'main .glossy', '.join-row a', '.google', '.made-by', '.nav-join', '.time-machine', '.mountain']) assert.ok(protect.split(', ').includes(sel), `${sel} is kept clear`);
  const rect = (left, top, right, bottom) => ({ left, top, right, bottom, width: right - left, height: bottom - top });
  const stick = node({
    style: { inset: '', getPropertyValue: () => '', setProperty() {} }, offsetWidth: 100, offsetHeight: 80, popover: null, showPopover() {}, setPointerCapture() {}, querySelector: () => null, getAnimations: () => [],
    getBoundingClientRect: () => rect(400, 300, 500, 380),
  });
  const clip = node({ parentElement: stick });
  const letter = node({ offsetLeft: 380, offsetTop: 280, offsetWidth: 320, offsetHeight: 320, offsetParent: null });
  boot({ lists: { 'img.clip': [clip], [protect]: [letter] } });
  stick.fire('pointerdown', { button: 0, pointerId: 1, pointerType: 'mouse', clientX: 450, clientY: 340 });
  stick.fire('pointermove', { pointerId: 1, pointerType: 'mouse', clientX: 470, clientY: 340 });
  stick.fire('pointerup', { pointerId: 1 });
  assert.equal(stick.style.inset, '192px auto auto 400px', 'pushed up by the smallest move, 8px clear of the letter');
});

test('with reduced motion pressing ring the alarm calls her awake while she sits at the pillow and lets the mood go when she goes back', () => {
  const bubble = node({ getAnimations: () => [], dataset: {} });
  const scene = node({ getAnimations: () => [] });
  const button = node();
  boot({ motion: false, pieces: { '.win-logo': bubble, '.ring-scene': scene, '.ring-btn': button } });
  button.fire('click', {});
  assert.equal(bubble.dataset.mood, 'awake', 'awake at the pillow');
  button.fire('click', {});
  assert.notEqual(bubble.dataset.mood, 'awake', 'and not awake once she is back');
});

const rectOf = (left, top, right, bottom) => ({ left, top, right, bottom, width: right - left, height: bottom - top });
const stickNode = (extra = {}) => {
  const s = node({
    style: { inset: '', getPropertyValue: () => '', setProperty() {} }, offsetWidth: 100, offsetHeight: 80, popover: null, showPopover() {}, setPointerCapture() {}, querySelector: () => null, getAnimations: () => [],
    getBoundingClientRect: () => rectOf(400, 300, 500, 380), ...extra,
  });
  return s;
};

test('the first arrow key measures where the clipping is before it enters the top layer, so it moves 16px from where it sat and never jumps to the page top', () => {
  let open = false;
  const stick = stickNode({ showPopover() { open = true; }, getBoundingClientRect: () => (open ? rectOf(0, 0, 100, 80) : rectOf(400, 300, 500, 380)) });
  boot({ lists: { 'img.clip': [node({ parentElement: stick })] } });
  stick.fire('keydown', { key: 'ArrowRight', preventDefault() {} });
  assert.equal(stick.style.inset, '300px auto auto 416px', 'centre 450 plus 16, less half its width');
});

test('the drop clamp measures the drawn art, the big canvas inside the clipping, not just its box', () => {
  const art = node({ getBoundingClientRect: () => rectOf(300, 200, 700, 500) });
  const stick = stickNode({ querySelector: (sel) => (sel === 'canvas' ? art : null) });
  const letter = node({ offsetLeft: 650, offsetTop: 150, offsetWidth: 250, offsetHeight: 370, offsetParent: null });
  const protect = require_protect();
  boot({ lists: { 'img.clip': [node({ parentElement: stick })], [protect]: [letter] } });
  stick.fire('pointerdown', { button: 0, pointerId: 1, pointerType: 'mouse', clientX: 450, clientY: 340 });
  stick.fire('pointermove', { pointerId: 1, pointerType: 'mouse', clientX: 470, clientY: 340 });
  stick.fire('pointerup', { pointerId: 1 });
  assert.notEqual(stick.style.inset, '', 'the art (300 to 700) overlaps the letter that starts at 650, though the box (400 to 500) does not, so it is moved');
  const left = parseFloat(stick.style.inset.split(' ').at(-1));
  assert.ok(left < 400 - 1, `pushed left of where it was, to ${left}`);
});

function require_protect() {
  return PROTECT_SELECTORS;
}

test('dropping the matterhorn while its wobble still runs still starts the drop feedback, which only waits for its own puff', () => {
  const mountain = node({ moved: true, getAnimations: () => [anim('wobble')], setAttribute() {}, getBoundingClientRect: () => ({ left: 0, top: 0, right: 80, bottom: 90, width: 80, height: 90 }), closest: () => null });
  boot({ pieces: { '.mountain': mountain } });
  mountain.fire('pointerup', {});
  assert.equal(mountain.classList.contains('dropped'), true, 'the puff starts although wobble is running');
});

test('narrowing the window pulls a dragged matterhorn back on screen, so a piece dragged to the right edge of a wide desk can still be reached on a phone', () => {
  const store = { '--dx': '1164px', '--dy': '0px' };
  const hero = { getBoundingClientRect: () => rectOf(0, 0, 1440, 700) };
  const mountain = node({
    style: { getPropertyValue: (k) => store[k] ?? '', setProperty: (k, v) => { store[k] = v; } },
    getBoundingClientRect: () => { const left = 100 + parseFloat(store['--dx']); return rectOf(left, 200, left + 80, 290); },
    setAttribute() {}, getAnimations: () => [], getClientRects: () => [{}], closest: () => hero,
  });
  const env = boot({ pieces: { '.mountain': mountain }, lists: { '.mountain': [mountain] } });
  env.sandbox.document.documentElement.clientWidth = 375;
  for (const fn of env.windowEvents.resize ?? []) fn({});
  const right = 100 + parseFloat(store['--dx']) + 80;
  assert.ok(right <= 375, `the matterhorn ends at ${right}, past the 375px screen`);
});

test('a mouse drag of the matterhorn never hops it afterwards, and the next plain press does', () => {
  const mountain = node({ moved: true, getAnimations: () => [], setAttribute() {}, getBoundingClientRect: () => ({ left: 0, top: 0, right: 80, bottom: 90, width: 80, height: 90 }), closest: () => null });
  const env = boot({ pieces: { '.mountain': mountain } });
  const press = () => { for (const fn of env.windowEvents.click ?? []) fn({ target: { closest: (sel) => (/\.mountain/.test(sel) ? mountain : null) }, detail: 1 }); };
  mountain.fire('click', { detail: 1 });
  press();
  assert.equal(mountain.classList.contains('hop'), false, 'the click that ends a drag does not hop it');
  assert.equal(mountain.moved, false, 'and the flag is cleared after the look');
  press();
  assert.equal(mountain.classList.contains('hop'), true, 'the next plain press hops it');
});

test('Enter and Space on the matterhorn act like a press, and the arrow keys still move it', () => {
  let clicks = 0;
  const style = {};
  const toy = node({
    click() { clicks++; }, style: { getPropertyValue: (k) => style[k] ?? '', setProperty: (k, v) => { style[k] = v; } },
    getBoundingClientRect: () => ({ left: 100, right: 144, top: 700, bottom: 744, width: 44, height: 44 }),
    closest: () => ({ getBoundingClientRect: () => ({ left: 0, right: 1440, top: 0, bottom: 800 }) }), getAnimations: () => [],
  });
  boot({ pieces: { '.mountain': toy } });
  let stopped = 0;
  for (const key of ['Enter', ' ']) toy.fire('keydown', { key, preventDefault() { stopped++; } });
  assert.equal(clicks, 2);
  assert.equal(stopped, 2);
  toy.fire('keydown', { key: 'ArrowRight', preventDefault() {} });
  assert.equal(style['--dx'], '16px');
});

test('the drop clamp measures the frame by its layout box, not its transformed one, so a window caught mid reveal animation cannot fool it', () => {
  const stick = stickNode();
  const frame = node({ offsetLeft: 380, offsetTop: 280, offsetWidth: 320, offsetHeight: 320, offsetParent: null, getBoundingClientRect: () => rectOf(0, 0, 10, 10) });
  boot({ lists: { 'img.clip': [node({ parentElement: stick })], [PROTECT_SELECTORS]: [frame] } });
  stick.fire('pointerdown', { button: 0, pointerId: 1, pointerType: 'mouse', clientX: 450, clientY: 340 });
  stick.fire('pointermove', { pointerId: 1, pointerType: 'mouse', clientX: 470, clientY: 340 });
  stick.fire('pointerup', { pointerId: 1 });
  assert.equal(stick.style.inset, '192px auto auto 400px', 'the real frame at 380 to 700 moves it, though its animated rect says 0 to 10');
});

const dropOn = (boxes, rectOfStick = rectOf(400, 300, 500, 380)) => {
  const stick = stickNode({ getBoundingClientRect: () => rectOfStick });
  boot({ lists: { 'img.clip': [node({ parentElement: stick })], [PROTECT_SELECTORS]: boxes } });
  const cx = (rectOfStick.left + rectOfStick.right) / 2;
  const cy = (rectOfStick.top + rectOfStick.bottom) / 2;
  stick.fire('pointerdown', { button: 0, pointerId: 1, pointerType: 'mouse', clientX: cx, clientY: cy });
  stick.fire('pointermove', { pointerId: 1, pointerType: 'mouse', clientX: cx + 20, clientY: cy });
  stick.fire('pointerup', { pointerId: 1 });
  return stick;
};
const frame = (left, top, width, height) => node({ offsetLeft: left, offsetTop: top, offsetWidth: width, offsetHeight: height, offsetParent: null });

test('the drop clamp never pushes a clipping off the page: a way out that would leave the screen is skipped for the next shortest one', () => {
  const stick = dropOn([frame(0, 0, 200, 900)], rectOf(10, 300, 110, 380));
  assert.equal(stick.style.inset, '300px auto auto 208px', 'left would be shorter but leaves the page, so it goes right, 8px clear');
});

test('the drop clamp deals with the biggest overlap first, so a small word inside a big frame does not steer it', () => {
  const stick = dropOn([frame(390, 290, 40, 20), frame(380, 280, 320, 320)]);
  assert.equal(stick.style.inset, '192px auto auto 400px');
});

test('a drop between two blocks of words that push it into each other still ends clear of both, because the free spot is searched for, not walked to', () => {
  const stick = stickNode({ getBoundingClientRect() { const m = /^(-?[\d.]+)px auto auto (-?[\d.]+)px$/.exec(this.style.inset); return m ? rectOf(+m[2], +m[1], +m[2] + 100, +m[1] + 80) : rectOf(400, 300, 500, 380); } });
  const boxes = [frame(380, 280, 320, 320), frame(0, 150, 1440, 120)];
  boot({ lists: { 'img.clip': [node({ parentElement: stick })], [PROTECT_SELECTORS]: boxes } });
  stick.fire('pointerdown', { button: 0, pointerId: 1, pointerType: 'mouse', clientX: 450, clientY: 340 });
  stick.fire('pointermove', { pointerId: 1, pointerType: 'mouse', clientX: 470, clientY: 340 });
  stick.fire('pointerup', { pointerId: 1 });
  const art = stick.getBoundingClientRect();
  for (const [left, top, width, height] of [[380, 280, 320, 320], [0, 150, 1440, 120]]) {
    const hit = art.right > left - 8 && art.left < left + width + 8 && art.bottom > top - 8 && art.top < top + height + 8;
    assert.equal(hit, false, `the art ${art.left},${art.top} to ${art.right},${art.bottom} overlaps the words at ${left},${top}`);
  }
});

test('taking the hop off a clipping never replays its entrance: the hop rule keeps the entrance in its list, so no pop is running when the drop is measured', async () => {
  const { motion } = await import('./source.mjs');
  const { declared } = await import('./css.mjs');
  const enter = declared('.stick', motion).animation;
  assert.equal(declared('.stick.hop', motion).animation, `${enter},hop .45s steps(4,start)`);
});

test('a hidden toy never moves when the window is resized: it measures as zeros, and clamping zeros would push it down by the top of the desk', () => {
  const store = { '--dx': '0px', '--dy': '0px' };
  const toy = node({
    style: { getPropertyValue: (k) => store[k] ?? '', setProperty: (k, v) => { store[k] = v; } },
    getBoundingClientRect: () => rectOf(0, 0, 0, 0), getClientRects: () => [], setAttribute() {}, getAnimations: () => [],
    closest: () => ({ getBoundingClientRect: () => rectOf(0, 64, 1440, 700) }),
  });
  const env = boot({ lists: { '.mountain, .float': [toy] } });
  for (let i = 0; i < 5; i++) for (const fn of env.windowEvents.resize ?? []) fn({});
  assert.deepEqual([store['--dx'], store['--dy']], ['0px', '0px']);
});

test('a clipping that has to sit flush against the words lands exactly flush even when the sums come out a hair over, because the overlap check allows half a pixel', () => {
  const scrollX = 300 - 8 - 182.4416095927265;
  const left = 452.3099378620153 - 100;
  const stick = stickNode({ getBoundingClientRect() { const m = /^(-?[\d.]+)px auto auto (-?[\d.]+)px$/.exec(this.style.inset); const x = m ? +m[2] - scrollX : left; return rectOf(x, 300, x + 100, 380); } });
  boot({ extra: { scrollX }, lists: { 'img.clip': [node({ parentElement: stick })], [PROTECT_SELECTORS]: [frame(300, 0, 1000, 2000)] } });
  stick.fire('pointerdown', { button: 0, pointerId: 1, pointerType: 'mouse', clientX: left + 50, clientY: 340 });
  stick.fire('pointermove', { pointerId: 1, pointerType: 'mouse', clientX: left + 60, clientY: 340 });
  stick.fire('pointerup', { pointerId: 1 });
  const art = stick.getBoundingClientRect();
  assert.ok(Math.abs(art.right - 182.4416095927265) < 1e-6, `the art ends at ${art.right}, not flush at 182.44`);
});

test('a key move off the words never jumps it, and a key move while it already touches the words leaves it where the key put it', () => {
  const free = stickNode({ getBoundingClientRect: () => rectOf(400, 300, 500, 380) });
  boot({ lists: { 'img.clip': [node({ parentElement: free })], [PROTECT_SELECTORS]: [frame(900, 100, 300, 300)] } });
  free.fire('keydown', { key: 'ArrowRight', preventDefault() {} });
  assert.equal(free.style.inset, '300px auto auto 416px');
  const touching = stickNode({ getBoundingClientRect: () => rectOf(400, 300, 500, 380) });
  boot({ lists: { 'img.clip': [node({ parentElement: touching })], [PROTECT_SELECTORS]: [frame(380, 280, 320, 320)] } });
  touching.fire('keydown', { key: 'ArrowDown', preventDefault() {} });
  assert.equal(touching.style.inset, '316px auto auto 400px', 'it was already on the words, so the key is not fought');
});

test('a key move into the words is pushed back out, 8px clear, by the shortest way', () => {
  const stick = stickNode({ getBoundingClientRect() { const m = /^(-?[\d.]+)px auto auto (-?[\d.]+)px$/.exec(this.style.inset); return m ? rectOf(+m[2], +m[1], +m[2] + 100, +m[1] + 80) : rectOf(400, 300, 500, 380); } });
  boot({ lists: { 'img.clip': [node({ parentElement: stick })], [PROTECT_SELECTORS]: [frame(520, 250, 300, 300)] } });
  stick.fire('keydown', { key: 'ArrowRight', preventDefault() {} });
  assert.equal(stick.style.inset, '300px auto auto 412px', 'the key put it 4px into the 8px margin, and it is pushed back out');
});

test('only the arrow keys move a clipping', () => {
  const stick = stickNode();
  boot({ lists: { 'img.clip': [node({ parentElement: stick })] } });
  let stopped = 0;
  for (const key of ['Enter', 'Tab', 'a', 'Escape']) stick.fire('keydown', { key, preventDefault() { stopped++; } });
  assert.equal(stopped, 0);
  assert.equal(stick.style.inset, '');
});

test('the frame box is its page spot minus the scroll, added up through every parent it sits in, so a nested frame on a scrolled page still clamps right', () => {
  const stick = stickNode({ getBoundingClientRect: () => rectOf(340, 200, 440, 280) });
  const outer = node({ offsetLeft: 300, offsetTop: 150, offsetWidth: 600, offsetHeight: 600, offsetParent: null });
  const frame = node({ offsetLeft: 80, offsetTop: 130, offsetWidth: 320, offsetHeight: 320, offsetParent: outer });
  boot({ extra: { scrollX: 20, scrollY: 100 }, lists: { 'img.clip': [node({ parentElement: stick })], [PROTECT_SELECTORS]: [frame] } });
  stick.fire('pointerdown', { button: 0, pointerId: 1, pointerType: 'mouse', clientX: 390, clientY: 240 });
  stick.fire('pointermove', { pointerId: 1, pointerType: 'mouse', clientX: 400, clientY: 240 });
  stick.fire('pointerup', { pointerId: 1 });
  assert.equal(stick.style.inset, '300px auto auto 272px', 'the frame is at page 380,280, which is 360,180 on this scrolled screen, and the stick leaves it by the left, 8px clear, in page spots');
});

test('a hidden protected element has no box, so it never pushes a clipping dropped near the page corner', () => {
  const stick = dropOn([node({ offsetLeft: 0, offsetTop: 0, offsetWidth: 0, offsetHeight: 0, offsetParent: null })], rectOf(0, 0, 100, 80));
  assert.equal(stick.style.inset, '0px auto auto 0px', 'it stayed in the corner it was dropped in');
});

test('John 2026-12-23: the list of things a clipping must not cover names the time machine now, not the phone, and is written out here and not read back from the app', () => {
  assert.doesNotMatch(PROTECT_SELECTORS, /(^|, )[.]glossy/, 'the fixed taskbar pills are never a no-drop zone on the page');
  assert.equal(PROTECT_SELECTORS, '.win-founder, div.letter, .byline, h1, h2, h3, .lede, input, main .glossy, main .drawn, .join-row a, .google, .made-by, .nav-join, .privacy, .time-machine, .mountain');
});

test('a small protected piece, narrower than 100px, still pushes a clipping away', () => {
  const stick = dropOn([frame(20, 20, 60, 30)], rectOf(10, 10, 110, 90));
  assert.notEqual(stick.style.inset, '10px auto auto 10px');
});

test('the grab strip above a clipping is a real hit area: it covers the drawn tape across the middle 70 percent, from 20px above to 4px inside', async () => {
  const { declared } = await import('./css.mjs');
  const strip = declared('.stick::after');
  assert.deepEqual([strip.position, strip.left, strip.right, strip.top, strip.height], ['absolute', '15%', '15%', '-1.25rem', '1.5rem']);
});
