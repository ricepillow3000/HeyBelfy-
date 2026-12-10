const KEY = 'heybelfy-sound';
const LEVEL = 0.2;
const BUSY = 8;

export const createSound = (Ctx, store) => {
  let ctx, master, noise, owed = false, lifted = false, recent = [];
  let muted = false;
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
    s.buffer = noise;
    s.loop = true;
    f.type = type;
    f.Q.setValueAtTime(q, t);
    f.frequency.setValueAtTime(f0, t);
    f.frequency.exponentialRampToValueAtTime(f1, t + dur);
    env(g, t, dur, peak, attack);
    s.connect(f).connect(g).connect(master);
    s.start(t, Math.random() * 0.5);
    s.stop(t + dur + 0.02);
  };
  const grains = (type, freq, t, offsets, width, peak, q = 1, to = freq, rise = false) => {
    const s = ctx.createBufferSource();
    const f = ctx.createBiquadFilter();
    const g = ctx.createGain();
    const end = offsets.at(-1) + width;
    s.buffer = noise;
    s.loop = true;
    f.type = type;
    f.Q.setValueAtTime(q, t);
    f.frequency.setValueAtTime(freq, t);
    if (to !== freq) f.frequency.exponentialRampToValueAtTime(to, t + end);
    g.gain.setValueAtTime(0, t);
    offsets.forEach((o, i) => {
      const p = peak * (rise ? 0.2 + (0.8 * (i + 1)) / offsets.length : 0.7 + 0.3 * ((i * 5) % 3) / 2);
      g.gain.linearRampToValueAtTime(p, t + o + 0.004);
      g.gain.linearRampToValueAtTime(0, t + o + width);
    });
    s.connect(f).connect(g).connect(master);
    s.start(t, Math.random() * 0.5);
    s.stop(t + end + 0.02);
  };
  const steps = (n, span, curve) => Array.from({ length: n }, (_, i) => span * (i / n) ** curve);

  const sounds = {
    tap: [0.05, (t) => tone('sine', [[880, 0], [640, 0.05]], t, 0.07, 0.5)],
    swoosh: [0.3, (t) => hiss('bandpass', 400, 1800, t, 0.35, 0.6, 0.12, 0.8)],
    flip: [0.05, (t, on) => tone('triangle', on ? [[620, 0], [880, 0.06]] : [[560, 0], [380, 0.06]], t, 0.08, 0.45)],
    pick: [0.05, (t) => tone('sine', [[740, 0], [700, 0.04]], t, 0.05, 0.4)],
    pickup: [0.1, (t) => {
      tone('sine', [[300, 0], [520, 0.07]], t, 0.09, 0.45);
      hiss('highpass', 3000, 3000, t, 0.03, 0.12, 0.004);
    }],
    setdown: [0.1, (t) => tone('sine', [[260, 0], [150, 0.08]], t, 0.1, 0.5)],
    winbtn: [0.08, (t) => {
      tone('square', [[1500, 0], [900, 0.03]], t, 0.04, 0.2);
      tone('square', [[1100, 0], [700, 0.03]], t + 0.05, 0.04, 0.14);
    }],
    pop: [1, (t) => {
      tone('sine', [[300, 0], [900, 0.06]], t, 0.1, 0.5);
      tone('triangle', [[700, 0], [1400, 0.16]], t + 0.08, 0.2, 0.3);
      tone('sine', [[1760, 0], [1760, 0.1]], t + 0.22, 0.14, 0.12);
    }],
    wave: [0.8, (t) => [988, 1319, 1175, 1319].forEach((f, i) => tone('triangle', [[f, 0], [f * 1.05, 0.09]], t + i * 0.1, 0.12, 0.28))],
    pout: [0.6, (t) => {
      tone('sine', [[520, 0], [330, 0.3]], t, 0.36, 0.4, 0.03);
      tone('sine', [[390, 0], [300, 0.24]], t + 0.1, 0.3, 0.2, 0.03);
    }],
    rustle: [0.25, (t) => grains('bandpass', 3000, t, [0, 0.035, 0.07, 0.11, 0.17], 0.03, 0.4, 0.7)],
    clank: [0.25, (t) => {
      [[620, 0.25], [1560, 0.18], [2340, 0.1]].forEach(([f, p]) => tone('sine', [[f, 0], [f * 0.98, 0.25]], t, 0.28, p, 0.003));
      tone('sine', [[470, 0], [460, 0.2]], t + 0.09, 0.22, 0.25, 0.003);
      hiss('bandpass', 3500, 3500, t, 0.02, 0.15, 0.003, 2);
    }],
    squish: [0.15, (t) => tone('sine', [[260, 0], [170, 0.07]], t, 0.09, 0.4)],
    boing: [0.3, (t, dir = 1) => {
      const f = dir < 0 ? 180 : 230;
      const wobble = Array.from({ length: 10 }, (_, k) => {
        const at = 0.07 + (k + 1) * 0.042;
        return [f * (0.9 + 0.7 * Math.exp(-(at - 0.07) * 5)) * (1 + (k % 2 ? -0.2 : 0.2) * Math.exp(-(at - 0.07) * 4)), at];
      });
      const pts = [[f, 0], [f * 2.2, 0.07], ...wobble];
      tone('sine', pts, t, 0.8, 0.5, 0.01);
      tone('triangle', pts.map(([hz, at]) => [hz * 2, at]), t, 0.6, 0.12, 0.01);
    }],
    ring: [0.8, (t) => [0, 0.08, 0.22, 0.3].forEach((o, i) => tone('square', [[i % 2 ? 1568 : 1318, 0], [i % 2 ? 1568 : 1318, 0.05]], t + o, 0.06, 0.22, 0.004))],
    squeak: [0.15, (t) => tone('triangle', [[900, 0], [1500, 0.05], [1150, 0.11]], t, 0.12, 0.32)],
    splash: [0.4, (t) => {
      hiss('bandpass', 500, 2200, t, 0.4, 0.6, 0.05, 0.6);
      tone('sine', [[500, 0], [900, 0.07]], t + 0.1, 0.09, 0.12);
      tone('sine', [[700, 0], [1200, 0.07]], t + 0.2, 0.09, 0.1);
    }],
    chime: [1, (t) => {
      tone('sine', [[784, 0], [784, 0.4]], t, 0.45, 0.4, 0.01);
      tone('sine', [[1047, 0], [1047, 0.5]], t + 0.13, 0.6, 0.4, 0.01);
      tone('sine', [[2094, 0], [2094, 0.4]], t + 0.13, 0.5, 0.06, 0.01);
    }],
    boop: [1, (t) => tone('sine', [[220, 0], [165, 0.18]], t, 0.22, 0.45, 0.01)],
    tug: [0.2, (t, side = 1) => {
      const k = side < 0 ? 0.88 : 1.12;
      grains('bandpass', 1400 * k, t, [0, 0.025, 0.05, 0.085, 0.12], 0.02, 0.55, 2);
      tone('triangle', [[140 * k, 0], [110 * k, 0.14]], t, 0.16, 0.12, 0.02);
    }],
    rip: [0.6, (t) => grains('bandpass', 1200, t, steps(24, 0.45, 0.7), 0.014, 0.55, 1.5, 4500, true)],
    carry: [0.7, (t) => grains('bandpass', 1800, t, steps(11, 0.6, 1), 0.04, 0.3, 0.5)],
    retape: [0.4, (t) => {
      hiss('bandpass', 700, 1700, t, 0.16, 0.22, 0.04, 1.2);
      tone('sine', [[150, 0], [70, 0.09]], t + 0.2, 0.11, 0.5, 0.005);
    }],
  };

  const play = (name, arg) => {
    if (ctx?.state !== 'running' || muted) return;
    const t = ctx.currentTime;
    recent = recent.filter((s) => s > t - 1);
    if (t - (last[name] ?? -9) < sounds[name][0] || recent.length >= BUSY) return;
    last[name] = t;
    recent.push(t);
    sounds[name][1](t + 0.005, arg);
  };

  const engine = Object.fromEntries(Object.keys(sounds).map((name) => [name, (arg) => play(name, arg)]));
  engine.unlock = () => {
    if (!ctx) {
      ctx = new Ctx();
      master = ctx.createGain();
      master.gain.value = muted ? 0 : LEVEL;
      const soft = ctx.createBiquadFilter();
      soft.type = 'lowpass';
      soft.frequency.value = 5000;
      master.connect(soft).connect(ctx.destination);
      noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
      noise.getChannelData(0).forEach((_, i, d) => { d[i] = Math.random() * 2 - 1; });
    }
    if (ctx.state !== 'running') ctx.resume();
  };
  engine.toggle = () => {
    muted = !muted;
    try { store.setItem(KEY, muted ? 'off' : 'on'); } catch {}
    master?.gain.setTargetAtTime(muted ? 0 : LEVEL, ctx.currentTime, 0.02);
    if (!muted) play('tap');
    return !muted;
  };
  Object.defineProperty(engine, 'muted', { get: () => muted });
  const pop = engine.pop;
  engine.pop = () => (ctx?.state === 'running' ? pop() : (owed = true));
  const owing = (greet) => () => (owed && ctx?.state === 'running' ? ((owed = false), pop()) : greet());
  engine.wave = owing(engine.wave);
  engine.pout = owing(engine.pout);
  const pickup = engine.pickup;
  engine.pickup = () => { lifted = true; pickup(); };
  const setdown = engine.setdown;
  engine.setdown = () => { if (lifted) { lifted = false; setdown(); } };
  return engine;
};

const wired = { downX: 0 };
const mouse = (e) => e.pointerType === 'mouse' && e.button === 0 && [];
const touch = (e) => e.pointerType !== 'mouse' && [];
const press = (sel, name) => [['pointerdown', sel, name, mouse], ['click', sel, name, touch]];
export const table = [
  ['click', '.speaker', 'toggle'],
  ['click', '.start', 'swoosh'],
  ['click', 'a[href], .button', 'tap'],
  ...press('.window-bar i', 'winbtn'),
  ['change', 'input[role=switch]', 'flip', (e) => [e.target.checked]],
  ['change', 'select', 'pick'],
  ['focusin', 'input[type=email]', 'pick'],
  ['pointerdown', '.float .window-bar', 'pickup', (e) => mouse(e) && !e.target.closest('i') && []],
  ['pointerup', '.float .window-bar', 'setdown', mouse],
  ...press('.toy-folder', 'rustle'),
  ...press('.toy-trash', 'clank'),
  ...press('.toy-phone', 'ring'),
  ...press('.toy-ball', 'squish'),
  ['pointerup', '.toy-ball', 'boing', (e) => mouse(e) && [e.clientX < wired.downX ? -1 : 1]],
  ...press('.px-seal', 'squeak'),
  ...press('.ocean', 'splash'),
  ['pointerover', '.logo-body', 'wave', (e) => e.pointerType === 'mouse' && !e.relatedTarget?.closest?.('.logo-body') && []],
  ...press('.logo-body', 'pout'),
];

export const wire = (doc, engine, Watch) => {
  const button = doc.querySelector('.speaker');
  const sync = () => button.setAttribute('aria-pressed', String(!engine.muted));
  button.hidden = false;
  sync();
  doc.addEventListener('pointerdown', (e) => {
    wired.downX = e.clientX;
    engine.unlock();
  }, true);
  for (const type of ['pointerup', 'keydown']) doc.addEventListener(type, engine.unlock, true);
  for (const type of new Set(table.map((row) => row[0]))) {
    doc.addEventListener(type, (e) => {
      const row = table.find(([ev, sel, , args = () => []]) => ev === type && e.target.closest?.(sel) && args(e));
      if (row) engine[row[2]](...(row[3]?.(e) ?? []));
      sync();
    });
  }
  const note = doc.querySelector('#form-note');
  new Watch(() => ({ ok: engine.chime, error: engine.boop })[note.dataset.state]?.())
    .observe(note, { attributes: true, attributeFilter: ['data-state'] });
  const hero = doc.querySelector('.win-logo');
  new Watch((_, watch) => {
    if (!hero.classList.contains('rive-on')) return;
    engine.pop();
    watch.disconnect();
  }).observe(hero, { attributes: true, attributeFilter: ['class'] });
};

const Ctx = globalThis.AudioContext ?? globalThis.webkitAudioContext;
let store;
try { store = localStorage; } catch {}
const engine = createSound(Ctx, store);
if (Ctx && globalThis.document?.querySelector('.speaker')) {
  wire(document, engine, MutationObserver);
  globalThis.belfySound = engine;
}
