import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { html, css, motion, outsideMedia } from './source.mjs';
import { declared, declaredAt, keyframes } from './css.mjs';
import { ratio, resolve } from './colour.mjs';
import { boot, node } from './boot.mjs';

const ROOMS = ['bed', 'desk', 'door', 'shelf'];
const cards = [...html.matchAll(/<article class="tile tile-(?:alarm|study|checkin|cheer)\b[^>]*>([\s\S]*?)<\/article>/g)].map((m) => m[1]);
const ALARM = [
  '<img class="waves l" src="img/wave-left.svg" width="78" height="132" alt="">',
  '<img src="img/clock.svg" width="454" height="126" alt="">',
  '<img class="waves r" src="img/wave-right.svg" width="51" height="142" alt="">',
  '<img src="img/ring-alarm.svg" width="466" height="102" alt="ring the alarm">',
];
const words = (s) => s.replace(/<[^>]+>/g, ' ').replace(/&#?\w+;/g, 'x').trim().split(/\s+/).filter(Boolean).length;
const spots = (d) => [...d.matchAll(/(-?[\d.]+)[ ,](-?[\d.]+)/g)].map((m) => [+m[1], +m[2]]);
const reduced = css.slice(css.lastIndexOf('@media (prefers-reduced-motion:reduce)'));

test('John 2026-12-23: mornings, then desk, hallway and shelf. Each card is one room photo, one short line about her and one small Belfy you can tap, acting out that line (2026-12-27: she is his drawing, and the mornings card also holds his alarm)', () => {
  assert.equal(cards.length, 4);
  cards.forEach((body, i) => {
    assert.deepEqual(body.match(/<img\b[^>]*>/g), [
      `<img class="room" src="img/place-${ROOMS[i]}.webp" width="1120" height="672" alt="" loading="lazy" decoding="async">`,
      '<img src="img/belfy-small.svg" width="204" height="204" alt="" decoding="async">',
      ...(i ? [] : ALARM),
    ], 'one photo and one Belfy, both keep their space while they load, and nothing else is drawn');
    assert.equal((body.match(/<button class="belfy-px" type="button"/g) || []).length, 1);
    const titles = [...body.matchAll(/<h3[^>]*>([^<]+)<\/h3>/g)].map((m) => m[1]);
    assert.equal(titles.length, 1);
    assert.ok(words(titles[0]) <= 8, `"${titles[0]}" stays short`);
    if (i) assert.doesNotMatch(body, /<p>|<h2/, 'the window names the place, so the one line is all a small room says');
  });
});

test('no app screen is left in the cards: no timer ring, no start focus button, no check in chips or face readout, no song player, no sticky note', () => {
  assert.equal(cards.length, 4);
  for (const body of cards) assert.doesNotMatch(body, /timer-btn|data-toggle|class="ring"|class="seg"|class="choices"|class="chips"|class="replies"|class="mood-face|class="cassette"|alarm-mood|class="song"|class="sticky"|start focus|how are you doing|amazing|heavy/);
});

test('John 2026-12-23: ringing the alarm brightens the bedroom photo like dawn, then it goes back by itself, with motion allowed only', () => {
  assert.equal(declared('.ringing .room', motion).animation, 'dawn 3.6s ease-in-out');
  const frames = keyframes('dawn');
  const edges = frames.filter(({ at }) => at.includes(0) || at.includes(100));
  assert.deepEqual(edges.flatMap(({ at, decls }) => at.map((stop) => [stop, decls.filter])), [[0, 'none'], [100, 'none']], 'it starts and ends as the plain photo');
  const middle = frames.filter((frame) => !edges.includes(frame));
  assert.ok(middle.length > 0, 'the photo changes in between');
  for (const { at, decls } of middle) assert.equal(decls.filter, declared('.woke .room', reduced).filter, `at ${at}% it is as bright as the still version`);
  const plain = css.replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/, '');
  assert.doesNotMatch(plain, /\.room[^{]*\{[^}]*animation/, 'nothing moves without motion');
});

test('John 2026-12-23: with reduced motion the first press keeps the bedroom photo bright and the second press turns it back', () => {
  const scene = node();
  const ring = node();
  boot({ motion: false, pieces: { '.ring-scene': scene, '.ring-btn': ring } });
  const light = () => (scene.classList.contains('woke') ? declared('.woke .room', reduced).filter : declared('.room').filter);
  assert.equal(light(), undefined, 'the plain photo at first');
  ring.fire('click');
  assert.equal(light(), 'brightness(1.35)');
  ring.fire('click');
  assert.equal(light(), undefined, 'the plain photo again');
  assert.match(html, /<div class="tile-body ring-scene">[\s\S]*?src="img\/place-bed\.webp"[\s\S]*?class="drawn ring-btn"/, 'the bedroom photo and the button share one scene');
});

test('John 2026-12-23: each photo runs edge to edge in its card, with no padding around it, and the day labels stay readable on any photo', () => {
  assert.equal(declared('.tile-body', outsideMedia).padding, undefined);
  assert.equal(declared('.place').margin, undefined);
  assert.deepEqual([declared('.room').width, declared('.room').height], ['100%', 'auto']);
  for (const day of ['good', 'bad']) {
    const svg = readFileSync(new URL(`../img/${day}-day.svg`, import.meta.url), 'utf8');
    const [, , wide, tall] = svg.match(/viewBox="([^"]+)"/)[1].split(' ').map(Number);
    const [paper, ink, ...more] = [...svg.matchAll(/<path fill="(#[0-9A-F]{6})"[^>]* d="([^"]+)"/g)].map(([, fill, d]) => ({ fill, spots: spots(d) }));
    assert.deepEqual(more, [], 'a box and his words, nothing else');
    assert.ok(ratio(resolve(ink.fill), resolve(paper.fill)) >= 4.5, `${day} day: each label brings its own light backing`);
    const size = (shape, k) => Math.max(...shape.spots.map((s) => s[k])) - Math.min(...shape.spots.map((s) => s[k]));
    assert.ok(size(paper, 0) > 0.9 * wide && size(paper, 1) > 0.9 * tall, `${day} day: the light backing fills his box`);
  }
});

test('John 2026-12-23: every room photo shows in its own shape at any width: the frame never sets a height, and the shape in the styles is the shape the page promises', () => {
  for (const width of [23.4, 60, 90]) {
    for (const sel of ['.place', '.days .place', '.tile-alarm .place']) {
      const frame = declaredAt(sel, width);
      assert.deepEqual([frame.height, frame['max-height'], frame['aspect-ratio']], [undefined, undefined, undefined], `${sel} at ${width}rem`);
    }
    const room = declaredAt('.room', width);
    const shapes = { bed: room, desk: room, door: room, shelf: room, good: { ...room, ...declaredAt('.days .room', width) }, bad: { ...room, ...declaredAt('.days .room', width) } };
    for (const [name, look] of Object.entries(shapes)) {
      const [w, h] = html.match(new RegExp(`src="img/place-${name}\\.webp" width="(\\d+)" height="(\\d+)"`)).slice(1).map(Number);
      const [across, down] = (look['aspect-ratio'] ?? `${w}/${h}`).split('/').map(Number);
      assert.equal(look.height, 'auto', `${name} at ${width}rem`);
      assert.ok(Math.abs(across / down - w / h) < 0.01, `${name} at ${width}rem is cut to ${across}/${down}, not ${w}/${h}`);
    }
  }
});

const WIDE = {
  320: { days: 125, bed: 254, day: 254 },
  375: { days: 152.5, bed: 309, day: 309 },
  820: { days: 375, bed: 754, day: 348 },
  1440: { days: 225, bed: 496, day: 287.3 },
};
const wideAt = (screen, name) => WIDE[screen][{ good: 'days', bad: 'days', bed: 'bed' }[name] ?? 'day'];
const HIGH = 96;
const SHADOW = declared('.belfy-px::after').top;
const places = [...html.matchAll(/<div class="place" style="([^"]*)"><img class="room" src="img\/place-(\w+)\.webp"[\s\S]*?<\/div>/g)].map(([, style, name]) => {
  const vars = Object.fromEntries(style.split(';').filter(Boolean).map((d) => d.split(':')));
  return { name, act: vars['--act'], vars: { ...vars, '--unit': ['good', 'bad'].includes(name) ? declared('.days .place')['--unit'] : '160' }, cell: ['good', 'bad'].includes(name) ? { ...declared('.belfy-px'), ...declared('.days .belfy-px') } : declared('.belfy-px') };
});
const measure = (text, vars, whole) => {
  let sum = text;
  for (let deep = 0; deep < 6 && sum.includes('var('); deep++) sum = sum.replace(/var\((--[\w-]+)(?:,([^()]*))?\)/g, (_, name, other) => `(${vars[name] ?? other})`);
  return new Function(`return ${sum.replaceAll('calc', '').replace(/([\d.]+)cqw/g, (_, n) => (n / 100) * vars['--unit']).replace(/([\d.]+)%/g, (_, n) => (n / 100) * whole).replace(/([\d.])(?:px|deg)/g, '$1')}`)();
};
const smooth = (x) => {
  const curve = (t, a, b) => 3 * (1 - t) ** 2 * t * a + 3 * (1 - t) * t ** 2 * b + t ** 3;
  let [low, high] = [0, 1];
  for (let i = 0; i < 30; i++) {
    const mid = (low + high) / 2;
    if (curve(mid, 0.42, 0.58) < x) low = mid; else high = mid;
  }
  return curve(low, 0, 1);
};
const REST = { '--dx-act': 0, '--lift': 0, '--turn': 0, '--grow': 1 };
const film = (place, name) => {
  const vars = { ...place.vars, '--u': `(${place.cell['--u']})` };
  const frames = name ? keyframes(name) : [];
  assert.ok(!name || frames.length > 0, `${place.name}: the ${name} act is drawn`);
  for (const { decls } of frames) for (const prop of Object.keys(decls)) assert.ok(prop in REST || prop === 'clip-path', `${place.name}: the ${name} act moves her with ${prop}, which this film cannot see`);
  const tracks = Object.entries(REST).map(([prop, rest]) => {
    const stops = new Map([[0, rest], [100, rest]]);
    for (const { at, decls } of frames) if (decls[prop] !== undefined) for (const stop of at) stops.set(stop, measure(decls[prop], vars, 0));
    return [prop, [...stops].sort((a, b) => a[0] - b[0])];
  });
  return Array.from({ length: name ? 101 : 1 }, (_, i) => i).map((time) => {
    const now = Object.fromEntries(tracks.map(([prop, stops]) => {
      const next = Math.max(1, stops.findIndex(([at]) => at >= time));
      const [[from, a], [to, b]] = [stops[next - 1], stops[next]];
      return [prop, a + (b - a) * smooth((time - from) / (to - from))];
    }));
    const all = { ...vars, ...now };
    const size = measure(place.cell.width, all, +vars['--unit']);
    const [across, up] = place.cell.translate.match(/calc\((?:[^()]|\([^()]*\))*\)/g).map((part) => measure(part, all, size));
    const x = measure(place.cell.left, all) + across + size / 2;
    const y = measure(place.cell.top, all) + up + size / 2;
    const shadow = y + measure(SHADOW, all, size) - size / 2;
    return { time, x, y, size, shadow, turn: now['--turn'], lift: now['--lift'], grow: now['--grow'] };
  });
};
const small = readFileSync(new URL('../img/belfy-small.svg', import.meta.url), 'utf8');
const grid = Number(small.match(/viewBox="0 0 (\d+) \1"/)[1]);
const drawn = [...small.matchAll(/ d="([^"]+)"/g)].flatMap(([, d]) => spots(d));
const corners = [...new Set(drawn.map(([, y]) => y))].flatMap((y) => {
  const row = drawn.filter((corner) => corner[1] === y).map(([x]) => x);
  return [[Math.min(...row), y], [Math.max(...row), y]];
});
const edges = ({ x, y, size, turn, grow }, bob) => {
  const [cos, sin] = [Math.cos(turn * Math.PI / 180), Math.sin(turn * Math.PI / 180)];
  const spun = corners.map(([cx, cy]) => {
    const [dx, dy] = [(cx / grid - 0.5) * size * grow, (cy / grid - 0.5) * size * grow];
    return [x + dx * cos - dy * sin, y + dx * sin + dy * cos - bob];
  });
  const [xs, ys] = [0, 1].map((k) => spun.map((spot) => spot[k]));
  return { left: Math.min(...xs), top: Math.min(...ys), right: Math.max(...xs), bottom: Math.max(...ys) };
};
const scenes = () => places.flatMap((place) => (place.name === 'bed' ? [[place, 'wake']] : [[place, place.act]]));

test('John 2026-12-23: Belfy stays inside her photo through her whole act at 320, 375, 820 and 1440 wide, with her gentle bob on top (2026-12-27: his drawing is the only picture of her)', () => {
  assert.deepEqual(places.map((p) => [p.name, p.act]), [['good', 'cheer'], ['bad', 'near'], ['bed', undefined], ['desk', 'nudge'], ['door', 'hello'], ['shelf', 'lookout']]);
  assert.ok(drawn.length > 400 && corners.length > 50, 'her drawing was read');
  const out = [];
  for (const [place, act] of scenes()) {
    const wide = +place.vars['--unit'];
    const frames = [...film(place), ...film(place, act)];
    for (const screen of Object.keys(WIDE)) {
      const pixel = wideAt(screen, place.name) / wide;
      let worst = { past: 0 };
      for (const frame of frames) for (const bob of act === 'wake' ? [0] : [0, 3.2 / pixel]) {
        const box = edges(frame, bob);
        for (const [side, past] of [['left', -box.left], ['top', -box.top], ['right', box.right - wide], ['bottom', box.bottom - HIGH]]) if (past > worst.past) worst = { side, past, time: frame.time };
      }
      if (worst.past > 0.01) out.push(`${place.name} ${act} at ${screen}: ${(worst.past * pixel).toFixed(1)}px past the ${worst.side} edge at ${worst.time}%`);
    }
  }
  assert.deepEqual(out, []);
});

test('John 2026-12-23: while she lifts, her shadow stays on the floor line of the photo', () => {
  const off = [];
  for (const [place, act] of scenes()) {
    const floor = +place.vars['--floor'];
    const frames = [...film(place), ...film(place, act)];
    if (act !== 'near') assert.ok(frames.some((frame) => frame.lift > 2), `${place.name}: she does lift`);
    const strays = frames.map((frame) => ({ time: frame.time, by: frame.shadow - floor })).sort((a, b) => Math.abs(b.by) - Math.abs(a.by));
    if (Math.abs(strays[0].by) > 0.5) off.push(`${place.name} ${act}: the shadow is ${Math.abs(strays[0].by).toFixed(1)} units ${strays[0].by < 0 ? 'above' : 'below'} the floor line at ${strays[0].time}%`);
  }
  assert.deepEqual(off, []);
});

test('John 2026-12-23: every small Belfy is at least 44 by 44px to tap at 320, 375, 820 and 1440 wide, through her whole act and while she hides in the bedroom', () => {
  const extra = parseFloat(declared('.belfy-px::before').inset) * -16;
  assert.ok(extra > 0, 'her tap area is bigger than she looks');
  const hidden = declared('.tile-alarm .belfy-px:not(:focus-visible)')['clip-path'].match(/^inset\((-?[\d.]+)% (-?[\d.]+)% (-?[\d.]+)% (-?[\d.]+)%\)$/).slice(1).map((n) => n / 100);
  const small = [];
  for (const { place, frames, screen } of scenes().flatMap(([place, act]) => {
    const frames = [...film(place), ...film(place, act)];
    return Object.keys(WIDE).map((screen) => ({ place, frames, screen }));
  })) {
    const pixel = wideAt(screen, place.name) / +place.vars['--unit'];
    const open = Math.min(...frames.map((frame) => frame.size * pixel + extra * 2));
    if (open < 44) small.push(`${place.name} at ${screen}: ${open.toFixed(1)}px`);
    if (place.name !== 'bed') continue;
    const size = frames[0].size * pixel;
    const [top, right, bottom, left] = hidden.map((cut) => Math.min(extra, -cut * size));
    const [w, h] = [size + left + right, size + top + bottom];
    if (Math.min(w, h) < 44) small.push(`bed while she hides at ${screen}: ${w.toFixed(1)} by ${h.toFixed(1)}px`);
  }
  assert.deepEqual(small, []);
});

test('John 2026-12-23: each act plays 3 times once its window is on screen, the bad day only once, and a tap plays a finished one again, but never the bad day one, which would jump back', () => {
  assert.equal(declared('.in .belfy-px', motion).animation, 'var(--act,none) var(--pace,5s) ease-in-out .8s 3 both');
  assert.equal(declared('.in .belfy-px[aria-label*="bad day"]', motion)['animation-iteration-count'], '1');
  assert.equal(declared('.ringing .belfy-px', motion).animation, 'wake 3.6s ease-in-out');
  const effect = { getComputedTiming: () => ({ iterations: 3 }) };
  for (const { act } of places.filter((p) => p.act)) {
    const playing = { animationName: act, effect, currentTime: 9000, playState: 'finished', finished: new Promise(() => {}) };
    const bob = { animationName: 'bob', effect: { getComputedTiming: () => ({ iterations: Infinity }) }, currentTime: 9000 };
    const px = node({ getAnimations: () => [playing, bob] });
    const { windowEvents } = boot();
    for (const heard of windowEvents.click) heard({ target: { closest: (sel) => (sel === '.belfy-px' ? px : null) } });
    assert.deepEqual([playing.currentTime, bob.currentTime], [act === 'near' ? 9000 : 0, 9000], `${act} starts over unless it is the bad day, her gentle bob is left alone`);
  }
});

test('John 2026-12-23: with reduced motion she stays still, and only the alarm button moves her, straight to her spot inside the bedroom photo', () => {
  const plain = css.replace(/@media \(prefers-reduced-motion:no-preference\)\{[\s\S]*?\n\}\n/, '');
  assert.notEqual(plain, css);
  assert.doesNotMatch(plain, /\.belfy-px[^{}]*\{[^}]*animation/, 'no act without motion');
  const movers = [...plain.replace(/@keyframes [^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}/g, '').matchAll(/([^{};]+)\{[^{}]*--(?:dx-act|lift|turn):[^{}]*\}/g)].map((m) => m[1].trim());
  assert.deepEqual(movers.filter((sel) => !sel.startsWith('@') && sel !== ':root'), ['.tile-alarm .woke .belfy-px']);
  for (const prop of ['--dx-act', '--lift', '--turn']) assert.match(css, new RegExp(`@property ${prop}\\{[^}]*initial-value:0(?:px|deg)\\}`), `${prop} rests at zero`);
  const bed = places.find((p) => p.name === 'bed');
  const woke = declared('.tile-alarm .woke .belfy-px', reduced);
  assert.equal(woke['clip-path'], 'none', 'and she is not cut by the door any more');
  const vars = { ...bed.vars, '--u': `(${bed.cell['--u']})` };
  assert.deepEqual([+vars['--bx'] + measure(woke['--dx-act'], vars), +vars['--by'] - measure(woke['--lift'], vars)], [+vars['--px'], +vars['--py']]);
});

test('the phone alarm panel is trimmed to 8px of padding above and below and 8px between its parts', () => {
  const panel = declaredAt('.try', 23.4);
  assert.deepEqual([panel.padding, panel.gap], ['var(--s2) var(--s3)', 'var(--s2)']);
  assert.deepEqual([declaredAt('.try', 90).padding, declaredAt('.try', 90).gap], ['var(--s3)', 'var(--s3)'], 'a laptop keeps the roomier panel');
});
