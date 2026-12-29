
const U = 0, S = 1, D = 2, C = 3, B = 4;
const TOC_FIELD = { [U]: 0, [S]: 1, [D]: 2, [C]: 3, [B]: 0 };

const component = { name: [4, S], parentId: [5, U] };
const node = { ...component, rotation: [15, D], scaleX: [16, D], scaleY: [17, D], opacity: [18, D], x: [13, D], y: [14, D] };
const drawable = { ...node, blendModeValue: [23, U], drawableFlags: [129, U] };
const vertex = { ...component, x: [24, D], y: [25, D] };
const paint = { ...component, isVisible: [41, B] };
const keyFrame = { frame: [67, U], interpolationType: [68, U], interpolatorId: [69, U] };
const smInput = { name: [138, S] };
const layerState = { flags: [536, U] };
const inputCondition = { inputId: [155, U] };

const TYPES = {
  Backboard: [23, {}],
  Artboard: [1, { name: [4, S], rotation: [15, D], scaleX: [16, D], scaleY: [17, D], opacity: [18, D],
    width: [7, D], height: [8, D], originX: [11, D], originY: [12, D], clip: [196, B], defaultStateMachineId: [236, U] }],
  Node: [2, node],
  Shape: [3, drawable],
  PointsPath: [16, { ...node, isClosed: [32, B] }],
  StraightVertex: [5, { ...vertex, radius: [26, D] }],
  CubicDetachedVertex: [6, { ...vertex, inRotation: [84, D], inDistance: [85, D], outRotation: [86, D], outDistance: [87, D] }],
  Fill: [20, { ...paint, fillRule: [40, U] }],
  Stroke: [24, { ...paint, thickness: [47, D], cap: [48, U], join: [49, U], transformAffectsStroke: [50, B] }],
  SolidColor: [18, { ...component, colorValue: [37, C] }],
  CubicEaseInterpolator: [28, { x1: [63, D], y1: [64, D], x2: [65, D], y2: [66, D] }],
  LinearAnimation: [31, { name: [55, S], fps: [56, U], duration: [57, U], speed: [58, D], loopValue: [59, U] }],
  KeyedObject: [25, { objectId: [51, U] }],
  KeyedProperty: [26, { propertyKey: [53, U] }],
  KeyFrameDouble: [30, { ...keyFrame, value: [70, D] }],
  KeyFrameColor: [37, { ...keyFrame, value: [88, C] }],
  StateMachine: [53, { name: [55, S] }],
  StateMachineTrigger: [58, smInput],
  StateMachineBool: [59, { ...smInput, value: [141, B] }],
  StateMachineLayer: [57, { name: [138, S] }],
  AnyState: [62, layerState],
  EntryState: [63, layerState],
  ExitState: [64, layerState],
  AnimationState: [61, { ...layerState, animationId: [149, U], speed: [292, D] }],
  StateTransition: [65, { stateToId: [151, U], flags: [152, U], duration: [158, U], exitTime: [160, U],
    interpolationType: [349, U], interpolatorId: [350, U] }],
  TransitionTriggerCondition: [68, inputCondition],
  TransitionBoolCondition: [71, { ...inputCondition, opValue: [156, U] }],
};

const LOOP = { oneShot: 0, loop: 1, pingPong: 2 };
export const JOIN = { miter: 0, round: 1, bevel: 2 };
export const CAP = { butt: 0, round: 1, square: 2 };
const TRANSITION = { disabled: 1, durationIsPercentage: 2, enableExitTime: 4, exitTimeIsPercentage: 8, pauseOnExit: 16, enableEarlyExit: 32 };
export const argb = (hex, alpha = 1) => ((Math.round(alpha * 255) << 24) | parseInt(hex.replace('#', ''), 16)) >>> 0;

export class Riv {
  artboards = [];
  artboard(props) { const a = new ArtboardB(props); this.artboards.push(a); return a; }
  write() { return encode(this); }
}

class ArtboardB {
  constructor(props) { this.objects = [['Artboard', props]]; this.animations = []; this.stateMachines = []; }
  add(type, props = {}, parent = 0) { this.objects.push([type, { ...props, parentId: parent }]); return this.objects.length - 1; }
  ease(x1, y1, x2, y2) { this.objects.push(['CubicEaseInterpolator', { x1, y1, x2, y2 }]); return this.objects.length - 1; }
  animation({ name, fps = 60, duration, loop = 'oneShot' }) {
    const a = { props: { name, fps, duration, loopValue: LOOP[loop] }, keys: new Map(), owner: this };
    a.key = (id, prop, frames) => keyAnim(a, id, prop, frames);
    this.animations.push(a); return this.animations.length - 1;
  }
  anim(index) { return this.animations[index]; }
  stateMachine(name) { const sm = new StateMachineB(name); this.stateMachines.push(sm); return sm; }
}

function keyAnim(a, id, prop, frames) {
  const [type] = a.owner.objects[id];
  const def = TYPES[type][1][prop];
  if (!def) throw new Error(`${type} has no animatable property "${prop}"`);
  const kfType = def[1] === C ? 'KeyFrameColor' : def[1] === D ? 'KeyFrameDouble' : null;
  if (!kfType) throw new Error(`${type}.${prop} is not a double or color`);
  if (!a.keys.has(id)) a.keys.set(id, new Map());
  a.keys.get(id).set(def[0], frames.map(([frame, value, ease = 'hold']) => [kfType, {
    frame, value,
    ...(ease === 'hold' ? {} : ease === 'linear' ? { interpolationType: 1 } : { interpolationType: 2, interpolatorId: ease }),
  }]));
}

class StateMachineB {
  inputs = []; layers = [];
  constructor(name) { this.name = name; }
  input(type, name, value) { this.inputs.push([type, value === undefined ? { name } : { name, value }]); return this.inputs.length - 1; }
  bool(name, value = false) { return this.input('StateMachineBool', name, value); }
  trigger(name) { return this.input('StateMachineTrigger', name); }
  layer(name) { const l = new LayerB(name, this); this.layers.push(l); return l; }
}

class LayerB {
  constructor(name, sm) { this.name = name; this.sm = sm; this.states = [['EntryState', {}], ['AnyState', {}], ['ExitState', {}]].map(([t, p]) => ({ t, p, out: [], kids: [] })); }
  state(t, p, kids = []) { this.states.push({ t, p, out: [], kids }); return this.states.length - 1; }
  animation(animationId, speed) { return this.state('AnimationState', speed === undefined ? { animationId } : { animationId, speed }); }
  go(from, to, { when = [], duration = 0, exitAt, ease } = {}) {
    let flags = 0; const p = { stateToId: to };
    if (duration) p.duration = duration;
    if (exitAt !== undefined) { flags |= TRANSITION.enableExitTime | TRANSITION.exitTimeIsPercentage; p.exitTime = exitAt; }
    if (ease !== undefined) { p.interpolationType = 2; p.interpolatorId = ease; }
    if (flags) p.flags = flags;
    const conds = when.map(([input, a]) => {
      const kind = this.sm.inputs[input][0];
      if (kind === 'StateMachineTrigger') return ['TransitionTriggerCondition', { inputId: input }];
      return ['TransitionBoolCondition', { inputId: input, opValue: a ? 0 : 1 }];
    });
    this.states[from].out.push([['StateTransition', p], ...conds]);
  }
}

function flatten(file) {
  const out = [['Backboard', {}]];
  for (const ab of file.artboards) {
    out.push(...ab.objects);
    for (const a of ab.animations) {
      out.push(['LinearAnimation', a.props]);
      for (const [objectId, props] of a.keys) {
        out.push(['KeyedObject', { objectId }]);
        for (const [propertyKey, frames] of props) out.push(['KeyedProperty', { propertyKey }], ...frames);
      }
    }
    for (const sm of ab.stateMachines) {
      out.push(['StateMachine', { name: sm.name }], ...sm.inputs);
      for (const l of sm.layers) {
        out.push(['StateMachineLayer', { name: l.name }]);
        for (const s of l.states) out.push([s.t, s.p], ...s.kids, ...s.out.flat());
      }
    }
  }
  return out;
}

class Bytes {
  buf = [];
  byte(b) { this.buf.push(b & 0xff); }
  varuint(n) { if (!(n >= 0)) throw new Error(`bad varuint ${n}`); do { let b = n % 128; n = Math.floor(n / 128); if (n) b |= 128; this.byte(b); } while (n); }
  u32(n) { for (let i = 0; i < 4; i++) this.byte(n >>> (8 * i)); }
  f32(x) { const v = new DataView(new ArrayBuffer(4)); v.setFloat32(0, x, true); for (let i = 0; i < 4; i++) this.byte(v.getUint8(i)); }
  raw(bytes) { this.varuint(bytes.length); for (const b of bytes) this.byte(b); }
}

function encode(file) {
  const objects = flatten(file);
  const toc = new Map();
  const body = new Bytes();
  for (const [type, props] of objects) {
    const t = TYPES[type]; if (!t) throw new Error(`unknown type ${type}`);
    body.varuint(t[0]);
    for (const [name, value] of Object.entries(props)) {
      if (value === undefined) continue;
      const def = t[1][name]; if (!def) throw new Error(`${type} has no property "${name}"`);
      const [key, field] = def;
      toc.set(key, field); body.varuint(key);
      if (field === U) body.varuint(value);
      else if (field === D) body.f32(value);
      else if (field === C) body.u32(value);
      else if (field === B) body.byte(value ? 1 : 0);
      else body.raw(new TextEncoder().encode(value));
    }
    body.varuint(0);
  }
  const head = new Bytes();
  for (const c of 'RIVE') head.byte(c.charCodeAt(0));
  head.varuint(7); head.varuint(3); head.varuint(0);
  const keys = [...toc.keys()];
  for (const k of keys) head.varuint(k);
  head.varuint(0);
  for (let i = 0; i < keys.length; i += 4) {
    let packed = 0;
    for (let j = 0; j < 4 && i + j < keys.length; j++) packed |= TOC_FIELD[toc.get(keys[i + j])] << (2 * j);
    head.u32(packed);
  }
  return Uint8Array.from([...head.buf, ...body.buf]);
}
