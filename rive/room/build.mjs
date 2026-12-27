import fs from 'node:fs';
import { Riv, argb, CAP, JOIN } from './riv.mjs';

const at = (path) => new URL(`../../site/${path}`, import.meta.url);
const to = (path) => (process.argv[2] ? `${process.argv[2]}/${path.split('/').pop()}` : at(path));
const TAU = Math.PI * 2;
const INK = '#1F2347', INDIGO = '#120C9E', PERI = '#8C97C9', MIST = '#C5CCE8', PAPER = '#FFFAF1', GLOW = '#FFDFA8', ROSE = '#DE98A4';
const both = (an, id, frames) => ['scaleX', 'scaleY'].forEach((p) => an.key(id, p, frames));

const fill = (ab, shape, hex, alpha = 1) => ab.add('SolidColor', { colorValue: argb(hex, alpha) }, ab.add('Fill', {}, shape));
const stroke = (ab, shape, hex, thickness, alpha = 1) => ab.add('SolidColor', { colorValue: argb(hex, alpha) }, ab.add('Stroke', { thickness, cap: CAP.round, join: JOIN.round }, shape));
const oval = (ab, shape, rx, ry = rx) => {
  const path = ab.add('PointsPath', { isClosed: true }, shape);
  const k = 0.5523;
  for (const [x, y, turn, reach] of [[rx, 0, 1, ry], [0, ry, 2, rx], [-rx, 0, 3, ry], [0, -ry, 0, rx]]) {
    const out = (turn * Math.PI) / 2;
    ab.add('CubicDetachedVertex', { x, y, outRotation: out, outDistance: reach * k, inRotation: out + Math.PI, inDistance: reach * k }, path);
  }
};
const line = (ab, shape, points, isClosed = false) => {
  const path = ab.add('PointsPath', { isClosed }, shape);
  for (const [x, y, radius = 0] of points) ab.add('StraightVertex', { x, y, radius }, path);
};
const box = (ab, shape, x, y, w, h, r = 0) => line(ab, shape, [[x, y, r], [x + w, y, r], [x + w, y + h, r], [x, y + h, r]], true);
const layer = (sm, name, animation) => {
  const l = sm.layer(name);
  l.go(0, l.animation(animation));
};

function timeMachine(riv) {
  const ab = riv.artboard({ name: 'TimeMachine', width: 120, height: 120, defaultStateMachineId: 0 });
  const root = ab.add('Node', { name: 'body', x: 60, y: 60 });
  const shape = (parent, props = {}) => ab.add('Shape', props, parent);
  const soft = ab.ease(0.42, 0, 0.58, 1), away = ab.ease(0.7, 0, 0.2, 1), spring = ab.ease(0.34, 1.56, 0.64, 1);

  const RX = 53, RY = 15, TILT = -0.32;
  const orbit = (name) => ab.add('Node', { name, rotation: TILT }, root);
  const arc = (parent, front) => {
    const s = shape(parent);
    const pts = Array.from({ length: 25 }, (_, i) => {
      const a = (front ? 0 : Math.PI) + (i / 24) * Math.PI;
      return [Math.cos(a) * RX, Math.sin(a) * RY];
    });
    line(ab, s, pts);
    stroke(ab, s, front ? PAPER : MIST, front ? 3 : 2.5, front ? 1 : 0.75);
  };
  const front = orbit('front');
  const moonFront = shape(front);
  oval(ab, moonFront, 5.5);
  stroke(ab, moonFront, INDIGO, 2.5);
  fill(ab, moonFront, GLOW);
  arc(front, true);

  const dial = ab.add('Node', { name: 'dial' }, root);
  const pin = shape(dial);
  oval(ab, pin, 3.4);
  fill(ab, pin, INDIGO);
  const hand = (hex, thickness, length) => {
    const s = shape(dial);
    line(ab, s, [[0, 0], [0, -length]]);
    stroke(ab, s, hex, thickness);
    return s;
  };
  const second = hand(ROSE, 1.8, 21);
  const minute = hand(INDIGO, 3.4, 19);
  const hour = hand(INDIGO, 4.2, 12);
  for (let i = 0; i < 12; i++) {
    const tick = shape(dial, { rotation: (i / 12) * TAU });
    line(ab, tick, [[0, -25], [0, i % 3 ? -26 : -22]]);
    stroke(ab, tick, i % 3 ? PERI : INDIGO, i % 3 ? 1.8 : 2.6);
  }
  const flash = shape(dial, { opacity: 0 });
  oval(ab, flash, 30);
  fill(ab, flash, GLOW);
  const face = shape(dial);
  oval(ab, face, 30);
  fill(ab, face, PAPER);
  const rim = shape(dial);
  oval(ab, rim, 36);
  fill(ab, rim, INDIGO);

  const back = orbit('back');
  const moonBack = shape(back);
  oval(ab, moonBack, 4.6);
  stroke(ab, moonBack, INDIGO, 2);
  fill(ab, moonBack, GLOW);
  arc(back, false);
  const halo = shape(root, { opacity: 0 });
  oval(ab, halo, 44);
  fill(ab, halo, GLOW, 0.35);

  const ROUND = 420, STEPS = 28;
  const ringing = ab.animation({ name: 'orbit', duration: ROUND, loop: 'loop' });
  for (const [moon, near] of [[moonFront, true], [moonBack, false]]) {
    const at = (f) => Array.from({ length: STEPS + 1 }, (_, i) => [(i / STEPS) * ROUND, f((i / STEPS) * TAU + 0.6), 'linear']);
    ab.anim(ringing).key(moon, 'x', at((a) => Math.cos(a) * RX));
    ab.anim(ringing).key(moon, 'y', at((a) => Math.sin(a) * RY));
    ab.anim(ringing).key(moon, 'opacity', Array.from({ length: STEPS + 1 }, (_, i) => [(i / STEPS) * ROUND, Math.sin((i / STEPS) * TAU + 0.6) >= 0 === near ? 1 : 0]));
  }
  const float = ab.animation({ name: 'float', duration: 300, loop: 'loop' });
  ab.anim(float).key(root, 'y', [[0, 60, soft], [150, 56.5, soft], [300, 60]]);
  ab.anim(float).key(root, 'rotation', [[0, -0.02, soft], [150, 0.03, soft], [300, -0.02]]);
  const beat = ab.animation({ name: 'seconds', duration: 3600, loop: 'loop' });
  ab.anim(beat).key(second, 'rotation', Array.from({ length: 60 }, (_, i) => [[i * 60, (i / 60) * TAU], [i * 60 + 50, (i / 60) * TAU, spring]]).flat().concat([[3600, TAU]]));

  const HOUR = (10 / 12) * TAU + TAU / 72, MINUTE = TAU / 6;
  const rest = ab.animation({ name: 'rest', duration: 6 });
  const hands = (a, turns) => {
    ab.anim(a).key(hour, 'rotation', turns ? [[0, HOUR, away], [84, HOUR - TAU]] : [[0, HOUR]]);
    ab.anim(a).key(minute, 'rotation', turns ? [[0, MINUTE, away], [84, MINUTE - TAU * 5]] : [[0, MINUTE]]);
  };
  hands(rest, 0);
  both(ab.anim(rest), dial, [[0, 1]]);
  ab.anim(rest).key(flash, 'opacity', [[0, 0]]);
  const travel = ab.animation({ name: 'travel', duration: 96 });
  hands(travel, 1);
  both(ab.anim(travel), dial, [[0, 1, soft], [10, 0.92, soft], [48, 1.06, soft], [84, 1.06, spring], [96, 1]]);
  ab.anim(travel).key(flash, 'opacity', [[0, 0, soft], [46, 0.9, soft], [96, 0]]);
  const dark = ab.animation({ name: 'dark', duration: 6 }), lit = ab.animation({ name: 'lit', duration: 6 });
  ab.anim(dark).key(halo, 'opacity', [[0, 0]]);
  ab.anim(lit).key(halo, 'opacity', [[0, 1]]);

  const sm = ab.stateMachine('TimeMachine');
  const hover = sm.bool('hover'), go = sm.trigger('travel');
  layer(sm, 'orbit', ringing);
  layer(sm, 'float', float);
  layer(sm, 'seconds', beat);
  const trip = sm.layer('travel');
  const [still, moving] = [rest, travel].map((a) => trip.animation(a));
  trip.go(0, still);
  trip.go(still, moving, { when: [[go]] });
  trip.go(moving, still, { exitAt: 100 });
  const light = sm.layer('hover');
  const [off, on] = [dark, lit].map((a) => light.animation(a));
  light.go(0, off);
  light.go(off, on, { when: [[hover, true]], duration: 180 });
  light.go(on, off, { when: [[hover, false]], duration: 260 });

  const point = (a, r) => `${(Math.sin(a) * r).toFixed(1)} ${(-Math.cos(a) * r).toFixed(1)}`;
  const ticks = Array.from({ length: 12 }, (_, i) => `<path d="M${point((i / 12) * TAU, 25)}L${point((i / 12) * TAU, i % 3 ? 26 : 22)}" stroke="${i % 3 ? PERI : INDIGO}" stroke-width="${i % 3 ? 1.8 : 2.6}"/>`).join('');
  const half = (sweep, hex, w, o) => `<path d="M${sweep ? RX : -RX} 0A${RX} ${RY} 0 0 1 ${sweep ? -RX : RX} 0" transform="rotate(${((TILT * 360) / TAU).toFixed(1)})" stroke="${hex}" stroke-width="${w}"${o}/>`;
  fs.writeFileSync(to('img/time-machine.svg'), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-60 -60 120 120" fill="none" stroke-linecap="round">${half(false, MIST, 2.5, ' opacity=".75"')}<circle r="36" fill="${INDIGO}"/><circle r="30" fill="${PAPER}"/>${ticks}<path d="M0 0L${point(HOUR, 12)}" stroke="${INDIGO}" stroke-width="4.2"/><path d="M0 0L${point(MINUTE, 19)}" stroke="${INDIGO}" stroke-width="3.4"/><circle r="3.4" fill="${INDIGO}"/>${half(true, PAPER, 3, '')}</svg>\n`);
}

const sealArt = fs.readFileSync(new URL('belfy-pixel.svg', import.meta.url), 'utf8');
const sealLayers = [...sealArt.matchAll(/<g fill="(#\w{6})">([\s\S]*?)<\/g>/g)].map(([, hex, inside]) => [hex, [...inside.matchAll(/<rect([^>]*)>/g)].map(([, a]) => ['x', 'y', 'width', 'height'].map((k) => +(a.match(new RegExp(`\\b${k}="([\\d.]+)"`))?.[1] ?? 0)))]);
function seal(ab, body) {
  const eyes = ab.add('Node', { y: -21 }, body), rest = ab.add('Node', {}, body);
  const isEye = ([x, y, w, h]) => y >= 7 && y + h <= 14 && ((x >= 9 && x + w <= 14) || (x >= 18 && x + w <= 23));
  for (const [parent, dy, mine] of [[eyes, 21, isEye], [rest, 0, (r) => !isEye(r)]]) {
    for (const [hex, rects] of [...sealLayers].reverse()) {
      const s = ab.add('Shape', {}, parent);
      for (const [x, y, w, h] of rects.filter(mine)) box(ab, s, x - 16, y - 32 + dy, w, h);
      fill(ab, s, hex);
    }
  }
  return eyes;
}

function pixelBelfy(riv) {
  const ab = riv.artboard({ name: 'Belfy', width: 40, height: 40, defaultStateMachineId: 0 });
  const soft = ab.ease(0.42, 0, 0.58, 1), pop = ab.ease(0.34, 1.56, 0.64, 1), quick = ab.ease(0, 0.6, 0.4, 1);
  const body = ab.add('Node', { x: 20, y: 36 });
  const eyes = seal(ab, body);
  const lids = ab.add('Shape', { opacity: 0 }, body);
  for (const x of [-7, 2]) box(ab, lids, x, -21, 5, 1);
  fill(ab, lids, INK);
  const under = ab.add('Shape', { opacity: 0 }, body);
  for (const x of [-7, 2]) box(ab, under, x, -25, 5, 7);
  fill(ab, under, '#FFFFFF');

  const breathe = ab.animation({ name: 'breathe', duration: 288, loop: 'loop' });
  ab.anim(breathe).key(body, 'y', [[0, 36, soft], [144, 33, soft], [288, 36]]);
  ab.anim(breathe).key(body, 'rotation', [[0, -0.025, soft], [144, 0.025, soft], [288, -0.025]]);
  const blink = ab.animation({ name: 'blink', duration: 330, loop: 'loop' });
  for (const [id, open] of [[eyes, 1], [lids, 0], [under, 0]]) ab.anim(blink).key(id, 'opacity', [[0, open], [250, 1 - open], [258, open], [272, 1 - open], [279, open], [330, open]]);
  const idle = ab.animation({ name: 'idle', duration: 6 }), poke = ab.animation({ name: 'poke', duration: 48 });
  both(ab.anim(idle), body, [[0, 1]]);
  ab.anim(poke).key(body, 'scaleX', [[0, 1, quick], [8, 1.16, soft], [20, 0.92, pop], [48, 1]]);
  ab.anim(poke).key(body, 'scaleY', [[0, 1, quick], [8, 0.8, soft], [20, 1.1, pop], [48, 1]]);
  const sm = ab.stateMachine('Belfy');
  const tap = sm.trigger('poke');
  layer(sm, 'breathe', breathe);
  layer(sm, 'blink', blink);
  const l = sm.layer('poke');
  const [calm, jelly] = [idle, poke].map((a) => l.animation(a));
  l.go(0, calm);
  l.go(calm, jelly, { when: [[tap]] });
  l.go(jelly, calm, { exitAt: 100 });
}

const riv = new Riv();
timeMachine(riv);
pixelBelfy(riv);
const bytes = riv.write();
fs.writeFileSync(to('rive/room.riv'), bytes);
console.log(`room.riv ${bytes.length} bytes`);
