const KEY = 'heybelfy-sound';
const LEVEL = 0.2;
const BUSY = 8;
const HUM = 0.05;

export const createSound = (Ctx, store) => {
  let ctx, master, noise, bell, recent = [];
  const hush = () => {
    if (!noise) {
      noise = ctx.createBuffer(1, ctx.sampleRate / 2, ctx.sampleRate);
      noise.getChannelData(0).forEach((_, i, d) => { d[i] = Math.random() * 2 - 1; });
    }
    return noise;
  };
  let muted = false, chosen = false, drone = [];
  try { muted = store.getItem(KEY) === 'off'; } catch {}
  const last = {};

  const env = (g, t, dur, peak, attack) => {
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(peak, t + attack);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  };
  const tone = (type, pts, t, dur, peak, attack = 0.008) => {
    const o = ctx.createOscillator();
    const g = ctx.createGain();
    o.type = type;
    o.frequency.setValueAtTime(pts[0][0], t);
    for (const [f, at] of pts.slice(1)) o.frequency.exponentialRampToValueAtTime(f, t + at);
    env(g, t, dur, peak, attack);
    o.connect(g).connect(master);
    o.start(t);
    o.stop(t + dur + 0.02);
  };
  const hiss = (type, f0, f1, t, dur, peak, attack = 0.02, q = 0.7) => {
    const s = ctx.createBufferSource();
    const f = ctx.createBiquadFilter();
    const g = ctx.createGain();
    s.buffer = hush();
    s.loop = true;
    f.type = type;
    f.Q.setValueAtTime(q, t);
    f.frequency.setValueAtTime(f0, t);
    f.frequency.exponentialRampToValueAtTime(f1, t + dur);
    env(g, t, dur, peak, attack);
    s.connect(f).connect(g).connect(master);
    s.start(t, Math.random() * noise.duration);
    s.stop(t + dur + 0.02);
  };
  const buzz = () => {
    if (drone.length || !chosen || ctx?.state !== 'running') return;
    drone = [120, 120.4].map((hz) => {
      const o = ctx.createOscillator();
      const f = ctx.createBiquadFilter();
      const g = ctx.createGain();
      o.type = 'sawtooth';
      o.frequency.value = hz;
      f.type = 'lowpass';
      f.frequency.value = 420;
      g.gain.setValueAtTime(0, ctx.currentTime);
      g.gain.linearRampToValueAtTime(HUM / 2, ctx.currentTime + 4);
      o.connect(f).connect(g).connect(master);
      o.start();
      return o;
    });
  };
  const quiet = () => {
    for (const o of drone) o.stop(ctx.currentTime + 0.1);
    drone = [];
  };
  const ringtone = () => {
    const rate = ctx.sampleRate;
    const buffer = ctx.createBuffer(1, rate * 1.6, rate);
    buffer.getChannelData(0).forEach((_, i, d) => {
      const at = (i / rate) % 0.5;
      const level = i < rate ? Math.max(0, Math.min(1, at / 0.02, (0.35 - at) / 0.05)) : 0;
      d[i] = 0.2 * level * (Math.sin(at * 880 * 2 * Math.PI) + Math.sin(at * 1100 * 2 * Math.PI));
    });
    return buffer;
  };
  const mm = (t, from, to, len, peak = 0.3) => {
    tone('sine', [[from, 0], [to, len]], t, len + 0.1, peak, 0.05);
    tone('sine', [[from * 2, 0], [to * 2, len]], t, len + 0.1, peak * 0.2, 0.05);
  };

  const sounds = {
    tap: [0.05, (t) => tone('sine', [[880, 0], [640, 0.05]], t, 0.07, 0.5)],
    swoosh: [0.3, (t) => hiss('bandpass', 400, 1800, t, 0.35, 0.6, 0.12, 0.8)],
    pick: [0.05, (t) => tone('sine', [[740, 0], [700, 0.04]], t, 0.05, 0.4)],
    winbtn: [0.08, (t) => {
      tone('square', [[1500, 0], [900, 0.03]], t, 0.04, 0.2);
      tone('square', [[1100, 0], [700, 0.03]], t + 0.05, 0.04, 0.14);
    }],
    hum: [0.15, (t) => mm(t, 320, 390, 0.12, 0.28)],
    chime: [1, (t) => {
      tone('sine', [[784, 0], [784, 0.4]], t, 0.45, 0.4, 0.01);
      tone('sine', [[1047, 0], [1047, 0.5]], t + 0.13, 0.6, 0.4, 0.01);
      tone('sine', [[2094, 0], [2094, 0.4]], t + 0.13, 0.5, 0.06, 0.01);
    }],
    boop: [1, (t) => tone('sine', [[220, 0], [165, 0.18]], t, 0.22, 0.45, 0.01)],
  };

  const play = (name) => {
    if (ctx?.state !== 'running' || muted) return;
    const t = ctx.currentTime;
    recent = recent.filter((s) => s > t - 1);
    if (t - (last[name] ?? -9) < sounds[name][0] || recent.length >= BUSY) return;
    last[name] = t;
    recent.push(t);
    sounds[name][1](t + 0.005);
  };

  const engine = Object.fromEntries(Object.keys(sounds).map((name) => [name, () => play(name)]));
  engine.prepare = () => {
    if (!ctx) {
      ctx = new Ctx();
      master = ctx.createGain();
      master.gain.value = muted ? 0 : LEVEL;
      const soft = ctx.createBiquadFilter();
      soft.type = 'lowpass';
      soft.frequency.value = 5000;
      master.connect(soft).connect(ctx.destination);
    }
  };
  engine.unlock = () => {
    engine.prepare();
    if (ctx.state !== 'running') ctx.resume().then(buzz);
    else buzz();
  };
  engine.ring = (on) => {
    if (on === Boolean(bell)) return;
    if (on) {
      engine.prepare();
      bell = ctx.createBufferSource();
      bell.buffer = ringtone();
      bell.loop = true;
      bell.connect(master);
      bell.start();
    } else {
      bell.stop();
      bell = null;
    }
  };
  engine.toggle = () => {
    muted = !muted;
    try { store.setItem(KEY, muted ? 'off' : 'on'); } catch {}
    master?.gain.setTargetAtTime(muted ? 0 : LEVEL, ctx.currentTime, 0.02);
    chosen = !muted;
    if (muted) quiet();
    else {
      play('tap');
      buzz();
    }
    return !muted;
  };
  Object.defineProperty(engine, 'muted', { get: () => muted });
  return engine;
};

const mouse = (e) => e.pointerType === 'mouse' && e.button === 0 && [];
const touch = (e) => e.pointerType !== 'mouse' && [];
const press = (sel, name) => [['pointerdown', sel, name, mouse], ['click', sel, name, touch]];
export const table = [
  ['click', '.speaker', 'toggle'],
  ['click', '.start', 'swoosh'],
  ['click', '.time-machine', 'hum'],
  ['click', '.toy', 'pick'],
  ['click', '.phone', 'pick'],
  ['click', '.note-tab', 'pick'],
  ['click', '.photo .bevel', 'winbtn'],
  ['click', '.task', 'winbtn'],
  ['click', '.mode-switch', 'winbtn'],
  ['click', '.bar-btn', 'winbtn'],
  ['click', '.desk-icon', 'pick'],
  ['click', 'a[href], .drawn[type=submit], .play', 'tap'],
  ...press('.window-bar i', 'winbtn'),
  ['focusin', 'input[type=email]', 'pick'],
];

export const wire = (doc, engine, Watch) => {
  const button = doc.querySelector('.speaker');
  const sync = () => button.setAttribute('aria-pressed', String(!engine.muted));
  button.hidden = false;
  sync();
  for (const type of ['pointerdown', 'pointerup', 'keydown']) doc.addEventListener(type, engine.unlock, true);
  const early = ['pointerover', 'focusin'];
  const prepare = () => {
    engine.prepare();
    for (const type of early) doc.removeEventListener(type, prepare, true);
  };
  for (const type of early) doc.addEventListener(type, prepare, true);
  for (const type of new Set(table.map((row) => row[0]))) {
    doc.addEventListener(type, (e) => {
      const row = table.find(([ev, sel, , args = () => []]) => ev === type && e.target.closest?.(sel) && args(e));
      if (row) engine[row[2]](...(row[3]?.(e) ?? []));
      sync();
    });
  }
  const scene = doc.querySelector('.ring-scene');
  if (scene) {
    const ring = () => engine.ring(scene.dataset.alarm === 'ringing' && !doc.hidden);
    new Watch(ring).observe(scene, { attributes: true, attributeFilter: ['data-alarm'] });
    doc.addEventListener('visibilitychange', ring);
  }
  for (const note of doc.querySelectorAll('.form-note')) {
    new Watch(() => ({ ok: engine.chime, error: engine.boop })[note.dataset.state]?.())
      .observe(note, { attributes: true, attributeFilter: ['data-state'] });
  }
};

const Ctx = globalThis.AudioContext ?? globalThis.webkitAudioContext;
let store;
try { store = localStorage; } catch {}
if (Ctx && globalThis.document?.querySelector('.speaker')) wire(document, createSound(Ctx, store), MutationObserver);
