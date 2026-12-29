import { test } from 'node:test';
import assert from 'node:assert/strict';
import { html, js } from './source.mjs';
import { createSound, wire } from '../sound.js';
import { FakeCtx, memory } from './fake-audio.mjs';

const SEALS = ['.win-logo', '.belfy-px', '.px-seal', '.gif', '.stick'];
const EVENTS = ['pointerover', 'pointerdown', 'pointerup', 'click', 'belfy-press', 'belfy-let-go'];

const page = () => {
  const on = {};
  const watched = [];
  const made = [];
  const classes = new Set();
  const part = { hidden: true, setAttribute() {}, classList: { contains: (name) => classes.has(name) } };
  const doc = {
    addEventListener: (type, fn) => (on[type] ??= []).push(fn),
    removeEventListener: (type, fn) => { on[type] = on[type].filter((f) => f !== fn); },
    querySelector: () => part,
    querySelectorAll: () => [],
  };
  const engine = createSound(class extends FakeCtx { constructor() { super(); made.push(this); } }, memory());
  wire(doc, engine, class { constructor(fn) { this.fn = fn; watched.push(this); } observe() {} disconnect() {} });
  engine.unlock();
  const quiet = made[0].nodes.length;
  const touch = (sel, type, pointerType) => {
    const target = { moved: true, closest: (s) => (s === sel ? target : null) };
    for (const fn of on[type] ?? []) fn({ target, pointerType, button: 0, relatedTarget: null });
  };
  return { touch, classes, watched, heard: () => made[0].nodes.length - quiet };
};

test('John 2026-12-24, "remove the noises from the seal animations": hovering, pressing, tapping or dragging any seal makes no sound', () => {
  for (const sel of SEALS) for (const type of EVENTS) for (const pointerType of ['mouse', 'touch', '']) {
    const p = page();
    p.touch(sel, type, pointerType);
    assert.equal(p.heard(), 0, `${type} (${pointerType || 'keyboard'}) on ${sel} makes a sound`);
  }
  const ring = page();
  ring.touch('.ring-btn', 'click', 'mouse');
  assert.ok(ring.heard() > 0, 'the ring the alarm button still plays');
});

test('Belfy waking up in her bubble is silent, even on the first touch after it', () => {
  const p = page();
  p.classes.add('rive-on');
  for (const w of p.watched) w.fn([], w);
  p.touch('.win-logo', 'pointerover', 'mouse');
  assert.equal(p.heard(), 0);
});

test('the page script plays no sound of its own, so coming near Belfy or pulling a seal photo is silent', () => {
  assert.doesNotMatch(js, /belfySound/);
});

test('no seal label promises a sound on a tap', () => {
  const labels = [...html.matchAll(/<button class="(?:belfy-px|win-logo|gif|stick)[^>]*aria-label="([^"]+)"/g)].map((m) => m[1]);
  assert.ok(labels.length >= 6);
  for (const label of labels) assert.doesNotMatch(label, /\bhear\b|\bhum\b/, label);
});
