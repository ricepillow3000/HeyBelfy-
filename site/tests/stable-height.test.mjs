import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { boot } from './boot.mjs';
import { css, html } from './source.mjs';
import { declared } from './css.mjs';

const read = (f) => readFileSync(new URL(`../${f}`, import.meta.url), 'utf8');
const page = (clientWidth, clientHeight) => { const vars = {}; return { clientWidth, clientHeight, dataset: {}, style: { getPropertyValue: (k) => vars[k], setProperty: (k, v) => { vars[k] = v; } } }; };
const resize = (env, w, h) => {
  Object.assign(env.docEl, { clientWidth: w, clientHeight: h });
  env.windowEvents.resize.forEach((fn) => fn());
  return env.docEl.style.getPropertyValue('--vh');
};

test('on a touch screen a bar showing or hiding never changes the page height, only a new width does', () => {
  const env = boot({ page: page(390, 664) });
  assert.equal(env.docEl.style.getPropertyValue('--vh'), '664px');
  assert.equal(resize(env, 390, 780), '664px', 'bars hidden: the first height holds');
  assert.equal(resize(env, 390, 600), '664px');
  assert.equal(resize(env, 844, 390), '390px', 'a turn is a new width, so it starts over');
});

test('with a mouse the page height follows the window', () => {
  const env = boot({ page: page(1440, 900), extra: { matchMedia: () => ({ matches: false, addEventListener() {} }) } });
  assert.equal(resize(env, 1440, 700), '700px');
  assert.equal(resize(env, 1440, 1000), '1000px');
});

test('the height cut-offs of the css and of app.js follow the pinned height, so a bar showing or hiding cannot flip a layout', () => {
  const used = [...new Set([...css.matchAll(/data-h~="((?:ge|gt)[\d.]+)"/g), ...read('app.js').matchAll(/flags\.includes\('((?:ge|gt)[\d.]+)'\)/g)].map((m) => m[1]))].sort();
  const listed = read('pin.js').match(/const CUTS = \[(.*)\];/)[1].replaceAll("'", '').split(', ').sort();
  assert.deepEqual(listed, used, 'every cut-off the css or app.js reads is set by pin.js and none is spare');
  assert.deepEqual([...css.matchAll(/@media[^{]*(?:min|max)-height:[^{]*/g)].map((m) => m[0]), ['@media (orientation:landscape) and (max-height:30rem)'], 'only the sideways phone still reads the window height');
  assert.doesNotMatch(read('app.js'), /(min|max)-height|innerHeight|clientHeight/, 'app.js never reads the window height itself');
  const env = boot({ page: page(390, 780) });
  assert.equal(env.docEl.dataset.h, 'ge30.01 ge35 ge44 ge47.01 ge48.01 gt43.99 gt46 gt47 gt48', '780px is 48.75rem');
  resize(env, 390, 700);
  assert.equal(env.docEl.dataset.h, 'ge30.01 ge35 ge44 ge47.01 ge48.01 gt43.99 gt46 gt47 gt48', 'a bar showing keeps every flag');
  resize(env, 360, 640);
  assert.equal(env.docEl.dataset.h, 'ge30.01 ge35', 'a new width reads the new height: 640px is 40rem');
});

test('the pinning script sits in the head before the stylesheet, with no defer or async, so the flags exist before the first paint', () => {
  const head = html.slice(0, html.indexOf('</head>'));
  assert.match(head, /<script src="pin\.js"><\/script>\s*<link rel="stylesheet" href="style\.css">/);
  assert.doesNotMatch(head.match(/<script src="pin\.js"[^>]*>/)[0], /defer|async|type=/);
  assert.doesNotMatch(read('pin.js'), /set(Timeout|Interval)|requestAnimationFrame|(^|\s)\/\/|\/\*/);
});

test('the bounce shows the top bar colour, never the bare white behind the page', () => {
  assert.equal(declared('.nav').background, 'var(--icy)');
  assert.equal(declared('body')['background-color'], 'var(--icy)', 'it paints the whole canvas, so the bounce past the top is the top bar colour');
  assert.equal(declared('html').background, undefined);
});
