import { test } from 'node:test';
import assert from 'node:assert/strict';
import { boot } from './boot.mjs';
import { css, html } from './source.mjs';

const page = (clientWidth, clientHeight) => { const vars = {}; return { clientWidth, clientHeight, dataset: {}, style: { getPropertyValue: (k) => vars[k], setProperty: (k, v) => { vars[k] = v; } } }; };
const resize = (env, w, h) => {
  Object.assign(env.docEl, { clientWidth: w, clientHeight: h });
  env.windowEvents.resize.forEach((fn) => fn());
  return [env.docEl.style.getPropertyValue('--vh'), env.docEl.dataset.phone];
};

test('HB-302: on a touch screen a bar showing or hiding never changes the page height or the phone layout, only a new width does', () => {
  const env = boot({ page: page(390, 844) });
  assert.deepEqual([env.docEl.style.getPropertyValue('--vh'), env.docEl.dataset.phone], ['844px', 'tall']);
  assert.deepEqual(resize(env, 390, 700), ['844px', 'tall'], 'bars back: the first height holds');
  assert.deepEqual(resize(env, 390, 900), ['844px', 'tall']);
  assert.deepEqual(resize(env, 360, 740), ['740px', 'short'], 'a new width starts over');
  assert.deepEqual(resize(env, 375, 812), ['812px', 'mid']);
});

test('HB-302: with a mouse the page height follows the window', () => {
  const env = boot({ page: page(1440, 900), extra: { matchMedia: () => ({ matches: false, addEventListener() {} }) } });
  assert.equal(resize(env, 1440, 700)[0], '700px');
  assert.equal(resize(env, 1440, 1000)[0], '1000px');
});

test('HB-302: no phone rule reads the live window height, and the pinning script runs before the first paint', () => {
  assert.deepEqual([...css.matchAll(/@media \(max-width:47\.99rem\)[^{]*height[^{]*/g)].map((m) => m[0]), []);
  assert.match(html.slice(0, html.indexOf('</head>')), /<script src="pin\.js"><\/script>\s*<link rel="stylesheet" href="style\.css">/);
});
