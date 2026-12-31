import { css, html } from './source.mjs';
import { rulesIn } from './css.mjs';
import { boot, node } from './boot.mjs';
import { createSound, wire } from '../sound.js';
import { Buf, FakeCtx, Gain, memory } from './fake-audio.mjs';

export const PHOTO = { 320: 254, 375: 309, 820: 754, 1440: 496 };
export const SPOTS = ['bed', 'door', 'wall'];
export const at = (wide, now = {}) => ({ wide, tall: wide < 500 ? 568 : 900, photo: PHOTO[wide], motion: true, alarm: 'idle', spot: 'door', focus: false, ...now });

const EMPTY = new Set(['meta', 'link', 'input', 'img', 'br', 'source']);
const nodes = [];
let open = null;
for (const [, close, tag, text, self] of html.replace(/<(script|style)\b[\s\S]*?<\/\1>/g, '').matchAll(/<(\/?)([a-z][a-z0-9]*)([^>]*?)(\/?)>/gi)) {
  let up = open;
  if (close) {
    while (up && up.tag !== tag) up = up.up;
    if (up) open = up.up;
    continue;
  }
  const one = { tag, up, kids: [], attrs: Object.fromEntries([...text.matchAll(/([\w:-]+)(?:="([^"]*)")?/g)].map((m) => [m[1], m[2] ?? ''])) };
  up?.kids.push(one);
  nodes.push(one);
  if (!self && !EMPTY.has(tag)) open = one;
}
const card = nodes.find((n) => n.attrs.id === 'alarm');
const inside = (n) => n !== null && (n === card || inside(n.up));
export const parts = nodes.filter(inside);
export const part = (name) => {
  const found = parts.find((n) => (n.attrs.class ?? '').split(' ').includes(name));
  if (!found) throw new Error(`the mornings window has no .${name}`);
  return found;
};

const commas = (list) => {
  const out = [''];
  let deep = 0;
  for (const c of list) {
    deep += (c === '(') - (c === ')');
    if (c === ',' && !deep) out.push('');
    else out[out.length - 1] += c;
  }
  return out.map((s) => s.trim());
};
const TOKEN = /::[\w-]+|:[\w-]+(?:\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))?|\.[\w-]+|#[\w-]+|\[[^\]]+\]|\*|[a-z][\w-]*/gi;
const nested = (t) => t.match(/^:(not|is|where|has)\((.*)\)$/s);
const weigh = (sel) => [...sel.matchAll(TOKEN)].reduce((sum, [t]) => {
  const list = nested(t);
  if (list) return sum + (list[1] === 'where' ? 0 : Math.max(...commas(list[2]).map(weigh)));
  return sum + (t[0] === '#' ? 1e4 : t.startsWith('::') || /^[a-z]/i.test(t) ? 1 : t === '*' ? 0 : 100);
}, 0);
const attr = (n, name, now) => {
  if (!(name in n.attrs)) return undefined;
  if (name === 'data-alarm') return now.alarm;
  if (name === 'data-spot') return now.spot;
  if (name === 'class' && n.attrs.class.split(' ').includes('reveal')) return `${n.attrs.class} in`;
  return n.attrs[name];
};
const is = (n, compound, now, drawn) => {
  const tokens = [...compound.matchAll(TOKEN)].map((m) => m[0]);
  return (tokens.find((t) => t.startsWith('::')) ?? '') === drawn && tokens.every((t) => {
    const list = nested(t);
    if (t.startsWith('::') || t === '*') return true;
    if (list) return list[1] !== 'has' && commas(list[2]).some((sel) => selects(n, sel, now, '')) === (list[1] !== 'not');
    if (t[0] === '.') return (attr(n, 'class', now) ?? '').split(' ').includes(t.slice(1));
    if (t[0] === '#') return n.attrs.id === t.slice(1);
    if (t[0] === '[') {
      const [, name, value] = t.match(/^\[([\w-]+)(?:="?([^"\]]*)"?)?\]$/) ?? [];
      const got = name && attr(n, name, now);
      return got !== undefined && (value === undefined || got === value);
    }
    if (t[0] === ':') return t === ':root' ? n.tag === 'html' : /^:focus(-visible)?$/.test(t) ? now.focus && n === part('belfy-px') : false;
    return n.tag === t.toLowerCase();
  });
};
function selects(n, sel, now, drawn) {
  const steps = [];
  let deep = 0;
  let text = '';
  for (const c of sel.trim().replace(/\s*([>+~])\s*(?![^(]*\))/g, '$1')) {
    deep += (c === '(' || c === '[') - (c === ')' || c === ']');
    if (!deep && /[\s>+~]/.test(c)) { steps.push(text, c); text = ''; } else text += c;
  }
  steps.push(text);
  const climb = (who, i, last) => {
    if (!who || !is(who, steps[i], now, last)) return false;
    if (!i) return true;
    const before = who.up?.kids.slice(0, who.up.kids.indexOf(who)) ?? [];
    if (steps[i - 1] === '>') return climb(who.up, i - 2, '');
    if (steps[i - 1] === '+') return climb(before.at(-1), i - 2, '');
    if (steps[i - 1] === '~') return before.some((b) => climb(b, i - 2, ''));
    for (let up = who.up; up; up = up.up) if (climb(up, i - 2, '')) return true;
    return false;
  };
  return climb(n, steps.length - 1, drawn);
}

const STARTS = {};
const rules = [];
(function walk(text, when) {
  for (let from = 0, open = text.indexOf('{'); open >= 0; open = text.indexOf('{', from)) {
    let deep = 1;
    let end = open + 1;
    for (; deep; end++) deep += (text[end] === '{') - (text[end] === '}');
    const head = text.slice(from, open).trim();
    const body = text.slice(open + 1, end - 1);
    if (/^@(media|supports)/.test(head)) walk(body, head.startsWith('@media') ? [...when, head] : when);
    else if (head.startsWith('@property')) STARTS[head.slice(9).trim()] = body.match(/initial-value:([^;}]+)/)[1];
    else if (!head.startsWith('@')) for (const { sels, decls } of rulesIn(`${head}{${body}}`)) for (const sel of sels) rules.push({ sel, decls, when, order: rules.length });
    from = end;
  }
}(css, []));
const size = (v) => parseFloat(v) * (v.endsWith('rem') ? 16 : 1);
const ASKS = {
  'min-width': (v, now) => now.wide >= size(v),
  'max-width': (v, now) => now.wide <= size(v),
  'min-height': (v, now) => now.tall >= size(v),
  'max-height': (v, now) => now.tall <= size(v),
  'prefers-reduced-motion': (v, now) => (v === 'reduce') !== now.motion,
  scripting: (v) => v === 'enabled',
};
const fits = (head, now) => head.split(',').some((query) => [...query.matchAll(/\(([\w-]+):\s*([^)]+)\)/g)].every(([, ask, v]) => ASKS[ask]?.(v.trim(), now) ?? false));

const maybe = new Map();
const candidates = (n, drawn) => {
  if (!maybe.has(n)) maybe.set(n, {});
  return maybe.get(n)[drawn] ??= rules.filter(({ sel }) => {
    const last = sel.replace(/\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)/g, '').split(/[\s>+~]/).at(-1);
    return (last.match(/::[\w-]+/)?.[0] ?? '') === drawn && (last.match(/\.[\w-]+/g) ?? []).every((c) => ` ${n.attrs.class ?? ''} in `.includes(` ${c.slice(1)} `)) && [n.tag, undefined].includes(last.match(/^[a-z][\w-]*/i)?.[0].toLowerCase());
  });
};
export const style = (n, now, drawn = '') => {
  const won = candidates(n, drawn).filter((r) => r.when.every((head) => fits(head, now)) && selects(n, r.sel, now, drawn)).sort((a, b) => weigh(a.sel) - weigh(b.sel) || a.order - b.order).flatMap((r) => Object.entries(r.decls));
  if (!drawn) won.push(...(n.attrs.style ?? '').split(';').filter(Boolean).map((d) => d.split(/:(.*)/s).slice(0, 2)));
  const strong = ([, v]) => /!important/.test(v);
  return Object.fromEntries([...won.filter((d) => !strong(d)), ...won.filter(strong)].map(([k, v]) => [k, v.replace(/\s*!important/, '')]));
};
const vars = (n, now, drawn = '') => Object.assign({}, STARTS, ...(function line(who) { return who ? [...line(who.up), style(who, now)] : []; }(n)), drawn ? style(n, now, drawn) : {});
export const fill = (text, n, now, drawn = '') => {
  const all = vars(n, now, drawn);
  let out = text;
  for (let i = 0; i < 9 && out.includes('var('); i++) out = out.replace(/var\((--[\w-]+)(?:,((?:[^()]|\([^()]*\))*))?\)/g, (_, name, other) => (name in all ? all[name].includes(' ') ? `(${all[name]})` : all[name] : other));
  return out;
};
export const length = (text, whole, n, now, drawn = '') => {
  const sum = fill(text, n, now, drawn).replaceAll('calc', '').replace(/\b(min|max)\(/g, 'Math.$1(').replace(/(\d*\.?\d+)(cqw|rem|px|%)/g, (_, v, unit) => `(${v * { cqw: now.photo / 100, rem: 16, px: 1, '%': whole / 100 }[unit]})`);
  return new Function(`return ${sum}`)();
};
const spaces = (text) => text.match(/(?:[^\s()]|\((?:[^()]|\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))*\))+/g);
const sides = (text) => { const [t, r = t, b = t, l = r] = spaces(text); return [t, r, b, l]; };
const both = (a, b) => { const box = { left: Math.max(a.left, b.left), top: Math.max(a.top, b.top), right: Math.min(a.right, b.right), bottom: Math.min(a.bottom, b.bottom) }; return { ...box, wide: Math.max(0, box.right - box.left), tall: Math.max(0, box.bottom - box.top) }; };

export const moves = (n, now, drawn = '') => {
  const { animation = 'none' } = style(n, now, drawn);
  return commas(fill(animation, n, now, drawn)).map((one) => ({ name: spaces(one).find((t) => /^[a-z][\w-]*$/.test(t) && !/^(infinite|linear|ease|ease-in|ease-out|ease-in-out|backwards|forwards|both|none|alternate)$/.test(t)), ms: size(one.match(/[\d.]+(?=m?s\b)/)?.[0] ?? '0') * (/[\d.]ms\b/.test(one) ? 1 : 1000), endless: /\binfinite\b/.test(one) })).filter((m) => m.name);
};

export const belfy = (now) => {
  const px = part('belfy-px');
  const own = style(px, now);
  const high = now.photo * 0.6;
  const photo = { left: 0, top: 0, right: now.photo, bottom: high };
  const wide = length(own.width, now.photo, px, now);
  const [dx, dy] = spaces(own.translate).map((t) => length(t, wide, px, now));
  const left = length(own.left, now.photo, px, now) + dx;
  const top = length(own.top, high, px, now) + dy;
  const [t, r, b, l] = own['clip-path'] === undefined || own['clip-path'] === 'none' ? [-1e4, -1e4, -1e4, -1e4] : sides(own['clip-path'].match(/^inset\((.*)\)$/)[1]).map((v) => length(v, wide, px, now));
  const cut = { left: left + l, top: top + t, right: left + wide - r, bottom: top + wide - b };
  const grown = sides(style(px, now, '::before').inset).map((v) => length(v, wide, px, now, '::before'));
  const seen = both(cut, photo);
  const under = style(px, now, '::after');
  const middle = top + length(under.top, wide, px, now, '::after');
  const deep = length(under.height, wide, px, now, '::after');
  const gone = under.display === 'none' || under.visibility === 'hidden' || under.opacity === '0' || under.content === 'none';
  return {
    x: left + wide / 2, y: top + wide / 2, wide, cut,
    body: both({ left, top, right: left + wide, bottom: top + wide }, seen),
    tap: both({ left: left + grown[3], top: top + grown[0], right: left + wide - grown[1], bottom: top + wide - grown[2] }, seen),
    shadow: { at: middle, shows: gone ? 0 : both({ left, right: left + wide, top: middle - deep / 2, bottom: middle + deep / 2 }, seen).tall },
  };
};

const NAMES = { ring: '.ring-btn', phone: '.alarm-phone', belfy: '.tile-alarm .belfy-px', scene: '.ring-scene', place: '.tile-alarm .place', say: '.alarm-say' };
export const visit = ({ motion = true, saved, extra, running = [], alarm = true } = {}) => {
  const watchers = [];
  const heard = {};
  const contexts = [];
  const live = (n, start = {}) => new Proxy(start, { set(all, k, v) { all[k] = v; for (const w of watchers) if (w.el === n() && (!w.opts?.attributeFilter || w.opts.attributeFilter.includes(`data-${k}`))) w.fn([], w); return true; } });
  const pieces = Object.fromEntries(Object.entries(NAMES).map(([name, sel]) => {
    const first = alarm ? part({ ring: 'ring-btn', phone: 'alarm-phone', belfy: 'belfy-px', scene: 'ring-scene', place: 'place', say: 'alarm-say' }[name]) : { attrs: {} };
    const attrs = { ...first.attrs };
    const piece = node({
      dataset: live(() => piece, Object.fromEntries(Object.entries(first.attrs).filter(([k]) => k.startsWith('data-')).map(([k, v]) => [k.slice(5), v]))),
      getAttribute: (k) => (k.startsWith('data-') ? piece.dataset[k.slice(5)] : attrs[k]) ?? null,
      setAttribute(k, v) { if (k.startsWith('data-')) piece.dataset[k.slice(5)] = String(v); else attrs[k] = String(v); },
      getAnimations: () => running,
      closest: (list) => (list.split(',').some((s) => s.trim() === `.${(first.attrs.class ?? '').split(' ').at(-1)}`) ? piece : null),
      set ariaLabel(v) { attrs['aria-label'] = String(v); },
    });
    return [sel, piece];
  }));
  pieces['.alarm-say'].textContent = alarm ? html.match(/<p class="alarm-say"[^>]*>([^<]*)</)?.[1].replaceAll('&#39;', "'") : '';
  const bubble = node();
  const mood = node();
  const env = boot({ motion, extra, pieces: { ...pieces, '.win-logo': bubble, '.mood': mood } });
  const speaker = { attrs: {}, setAttribute(k, v) { this.attrs[k] = v; } };
  const doc = {
    hidden: false,
    addEventListener: (type, fn) => (heard[type] ??= []).push(fn),
    removeEventListener: (type, fn) => { heard[type] = heard[type].filter((f) => f !== fn); },
    querySelector: (sel) => (sel === '.speaker' ? speaker : alarm ? pieces[sel] ?? null : null),
    querySelectorAll: () => [],
  };
  const engine = createSound(class extends FakeCtx {
    constructor() { super(); contexts.push(this); }
    createBuffer(ch, length, rate) { const data = new Float32Array(length); return { length, sampleRate: rate, numberOfChannels: ch, duration: length / rate, getChannelData: () => data, copyToChannel: (from) => data.set(from) }; }
  }, memory(saved));
  wire(doc, engine, class { constructor(fn) { this.fn = fn; } observe(el, opts) { Object.assign(this, { el, opts }); watchers.push(this); } disconnect() { this.el = null; } });
  const send = (type, target, more = {}) => { for (const fn of [...(heard[type] ?? [])]) fn({ type, target, button: 0, pointerType: 'mouse', detail: 1, ...more }); };
  const click = (target, more) => {
    target.fire?.('click', { target, detail: 1, ...more });
    for (const fn of target.fire ? env.windowEvents.click : []) fn({ target, detail: 1, ...more });
    send('click', target, more);
  };
  const press = (target, more) => { for (const type of ['pointerover', 'pointerdown', 'pointerup']) send(type, target, more); click(target, more); };
  const dish = { closest: (list) => (list === '.speaker' ? dish : null) };
  const [scene, place, she] = [NAMES.scene, NAMES.place, NAMES.belfy].map((sel) => pieces[sel]);
  const master = () => contexts[0].nodes.find((n) => n instanceof Gain);
  return {
    env, pieces, she, place, bubble, mood, engine,
    press: (name, more) => press(pieces[NAMES[name]], more),
    bareClick: (name) => click(pieces[NAMES[name]]),
    mute: () => press(dish),
    hide(on) { doc.hidden = on; doc.visibilityState = on ? 'hidden' : 'visible'; send('visibilitychange', doc); },
    get state() { return scene.dataset.alarm; },
    get spot() { return place.dataset.spot; },
    get line() { return pieces[NAMES.say].textContent; },
    get name() { return she.getAttribute('aria-label'); },
    get nodes() { return contexts[0]?.nodes.length ?? 0; },
    get ctx() { return contexts[0]; },
    get master() { return master(); },
    get loops() { return contexts[0]?.nodes.filter((n) => n instanceof Buf && n.loop && n.starts.length && !n.stops.length) ?? []; },
    get rings() { return contexts[0]?.state === 'running' && master().gain.calls.at(-1)[1] > 0 ? this.loops.length : 0; },
  };
};
