import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const code = readFileSync(new URL('../pin.js', import.meta.url), 'utf8') + readFileSync(new URL('../app.js', import.meta.url), 'utf8');
export const flush = async () => { for (let i = 0; i < 12; i++) await Promise.resolve(); };

export const node = (extra = {}) => {
  const heard = {};
  return {
    heard,
    dataset: {},
    classList: { on: new Set(), add(c) { this.on.add(c); }, remove(c) { this.on.delete(c); }, toggle(c, force) { const on = force ?? !this.on.has(c); this.on[on ? 'add' : 'delete'](c); return on; }, contains(c) { return this.on.has(c); } },
    style: { getPropertyValue: () => '', setProperty() {} },
    addEventListener(type, fn) { (heard[type] ??= []).push(fn); },
    fire(type, e = {}) {
      const event = { preventDefault() {}, ...e };
      for (const fn of heard[type] ?? []) fn(event);
    },
    getAnimations: () => [],
    querySelector: () => null,
    querySelectorAll: () => [],
    getAttribute() { return null; },
    setAttribute() {},
    toggleAttribute(name, force) { const on = force ?? !this.flags?.[name]; (this.flags ??= {})[name] = on; return on; },
    after() {},
    dispatchEvent(event) {
      for (const fn of heard[event.type] ?? []) fn(event);
      return true;
    },
    remove() {},
    scrollIntoView(o) { (this.scrolled ??= []).push(JSON.stringify(o)); },
    matches: () => false,
    contains: () => false,
    setPointerCapture() {},
    getClientRects: () => [{}],
    getBoundingClientRect: () => ({ left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0 }),
    ...extra,
  };
};

export const fakeRive = ({ face = 0, fail = false } = {}) => {
  const made = [];
  const nodes = { HoverBlink: { x: 0, y: 0 }, Face: { rotation: face } };
  class Rive {
    constructor(options) {
      if (fail) throw new Error('Unable to create WebGL context');
      this.options = options;
      this.on_ = {};
      this.paused = 0;
      this.played = 0;
      this.booleans = { hover: { value: false, handlers: [], on(fn) { this.handlers.push(fn); } }, down: { value: false, handlers: [], on(fn) { this.handlers.push(fn); } } };
      this.viewModelInstance = { boolean: (name) => this.booleans[name], number: () => ({ value: 0 }), trigger: () => ({ trigger() {}, on() {} }) };
      this.artboard = { node: (name) => nodes[name] };
      this.bounds = { maxX: 332, maxY: 269 };
      made.push(this);
    }
    on(type, fn) { (this.on_[type] ??= []).push(fn); }
    advance(seconds) { for (const fn of this.on_.advance ?? []) fn({ data: seconds }); }
    pause() { this.paused++; }
    play() { this.played++; }
    resizeToCanvas() {}
    drawFrame() {}
    cleanup() {}
  }
  return { made, nodes, api: { Rive, Layout: class { constructor(o) { Object.assign(this, o); } }, Fit: { Fill: 'fill' }, EventType: { Advance: 'advance' }, RuntimeLoader: { setWasmUrl() {}, setWasmFallbackUrl() {} } } };
};

export const boot = ({ motion = true, storage = {}, pieces = {}, lists = {}, fetch, brokenStorage = false, trapped = false, page = {}, rive, belfySound, search = '', extra = {} } = {}) => {
  const observers = [];
  const media = [];
  const windowEvents = {};
  const appended = [];
  const doc = node();
  const button = node();
  const formNote = node();
  const form = node({ email: node({ validity: { valid: true }, setAttribute() {}, removeAttribute() {}, focus() {} }), website: { value: trapped ? 'http://spam' : '' }, action: '/api/waitlist', reset() { this.resets = (this.resets ?? 0) + 1; }, querySelector: (sel) => (sel === '.form-note' ? formNote : button) });
  const docEl = node({ clientWidth: 1440, clientHeight: 900, scrollHeight: 3000, dataset: {}, ...page });
  const sandbox = {
    URLSearchParams,
    CustomEvent: class { constructor(type, init) { this.type = type; Object.assign(this, init); } },
    rive,
    belfySound,
    history: { pushState() {}, replaceState() {} },
    getComputedStyle: () => ({ position: 'absolute', rotate: 'none' }),
    location: { search, hash: '' },
    devicePixelRatio: 1,
    scrollX: 0,
    scrollY: 0,
    FormData: class { *[Symbol.iterator]() { yield ['email', 'a@b.co']; } },
    fetch,
    localStorage: brokenStorage
      ? { getItem() { throw new Error('blocked'); }, setItem() { throw new Error('blocked'); } }
      : { getItem: (k) => storage[k] ?? null, setItem: (k, v) => { storage[k] = String(v); }, removeItem: (k) => { delete storage[k]; } },
    addEventListener(type, fn) { (windowEvents[type] ??= []).push(fn); },
    matchMedia: (query) => { const list = { matches: query.endsWith('reduce)') ? !motion : motion, addEventListener: (type, fn) => media.push({ q: query, query: list, type, fn }) }; return list; },
    ResizeObserver: class { observe() {} },
    DocumentTimeline: class {},
    KeyframeEffect: class {},
    Animation: class { finished = { then() {} }; play() {} },
    ...extra,
    IntersectionObserver: class { constructor(fn, options) { this.fn = fn; this.options = options; this.watching = new Set(); observers.push(this); } observe(el) { this.watching.add(el); } unobserve(el) { this.watching.delete(el); } },
    document: Object.assign(doc, {
      readyState: 'loading',
      documentElement: docEl,
      body: node(),
      head: node({ append(el) { appended.push(el); } }),
      querySelector: (sel) => pieces[sel] ?? node(),
      getElementById: (id) => pieces[`#${id}`] ?? (id === 'note-hero' ? formNote : node()),
      querySelectorAll: (sel) => lists[sel] ?? (sel === '.waitlist' ? [form] : []),
      createElement: () => node(),
    }),
  };
  vm.runInNewContext(code, sandbox);
  return { docEl, sandbox, observers, media, form, button, formNote, storage, windowEvents, pieces, appended };
};
